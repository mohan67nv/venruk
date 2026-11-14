# Venruk — Cursor Composer Build Handoff Report

**Purpose:** Brief Claude Fable on what Cursor Composer has built, what works today, architecture, and what remains per the master production sprint plan.  
**Audience:** Claude Fable (competitive enhancement / product strategy)  
**Date:** 2026-07-20  
**Repo:** `venruk` on branch `dev`  
**Authority:** [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md) · [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md)

---

## 1. Executive summary

Venruk is an **engineering intelligence platform** (scan → understand → fix → document → learn), not a point PR-review tool. The codebase is **broad and real** (~1,100+ Python modules, 473 test files, native scanner engine, FastAPI API, Next.js “Face” dashboard). Production **depth** is uneven: backend ~88%, frontend experience ~88% (post P-04), honest overall readiness ~84% toward GA at P-10.

**Cursor Composer has executed P-00 through P-04 completely**, **P-05 Wave 1 + Wave 2 locally** (Wave 2 commit pending at time of writing), and recent CI fixes on `origin/dev`. **Wave 3 of P-05 is explicitly not started.**

**North-star outcomes (master plan):**

| Outcome | Target |
|---------|--------|
| Day-One customer | Stranger → install → connect repo → first scan → first blueprint → dashboard **< 15 min** |
| PR Velocity (G-23) | GitHub App → PR Check + review comment **< 3 min** |
| Platform Velocity (G-24) | Portfolio intelligence, fix-with-proof, outcome learning, executive artifacts |

**Positioning:** Compete with Greptile on PR speed (acquisition); leap ahead on platform moat (retention).

---

## 2. What Venruk is (architecture in one page)

### 2.1 Layered system

```
┌─────────────────────────────────────────────────────────────────┐
│  Face (Next.js static export) — Workspace UI, VDS design system │
│  Engineering · Execution · Organization · Knowledge · Settings  │
└────────────────────────────┬────────────────────────────────────┘
                             │ BFF: /v1/api/*, /api/workspace/*
┌────────────────────────────▼────────────────────────────────────┐
│  FastAPI Dashboard + Product routes (face_service.py)           │
│  Projections (batch_a/b/c) → widget DTOs per workspace view     │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│  Product programs PC-01…PC-08 + scanners + intelligence store   │
│  scan · fleet · copilot · execution · knowledge · learning      │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│  CLI (30+ command groups) · worker · MCP · GitHub App handler   │
│  Postgres/filesystem intelligence store · Helm deploy           │
└─────────────────────────────────────────────────────────────────┘
```

**Frozen architecture:** VPAS (`docs/architecture/06-Venruk_VPAS/`) — no redesign during GA sprint.

**Rule:** Visualization consumes scan/knowledge facts; it does not invent them (EKPP K1 guardrails).

### 2.2 Workspace model (Face UX)

Six primary workspace paths (P-02 shell):

| Path | Purpose | Sprint owner |
|------|---------|--------------|
| `/` | Home mission control | P-02 (M001) |
| `/engineering` | Scan, widgets, PR review, repository face modes | P-03, P-05 |
| `/execution` | Fix queue, approve/reject, timeline, validation | P-04 |
| `/organization` | Portfolio, projects, people, reports, scan history | P-05 |
| `/knowledge` | Blueprints, passport, DNA, publish | P-05 |
| `/settings` | Admin (integrations, billing, SSO) | P-08 |

**Mock registry:** 39 dashboard mocks (M001–M039) in `FRONTEND/MOCK_REGISTRY.json` — build authority for every route.

**BFF pattern:** Frontend calls `/v1/api/workspace/view/{fleet|repository|…}` and domain routes; `ProjectionBuilder` + `batch_*.py` assemble widget payloads from scan/workspace state.

### 2.3 Data flow (typical scan → dashboard)

1. User connects repo / runs `venruk scan` or API scan job.
2. Native engine + compose runners produce findings + artifacts (ImportGraph, SARIF, etc.).
3. Intelligence store persists workspace snapshot.
4. `ProjectionBuilder` builds engineering/repository views.
5. Face widgets render DTOs (Batch A/B/C widgets).
6. Execution/knowledge products consume same store for fix and publish loops.

---

## 3. Sprint execution status (P-00 → P-05)

| Sprint | Status | Exit evidence |
|--------|--------|---------------|
| **P-00** Repository alignment | ✅ Complete | Full test suite green; `make check`; test-gate 1555+ paths; nightly CI workflow |
| **P-01** Design system (VDS) | ✅ Complete | Tokens, 5 themes, primitives, motion, axe fixtures, `make face-build` |
| **P-02** Platform shell | ✅ Complete | Auth, org switcher, command palette, notifications BFF, OIDC stub, 6 routes |
| **P-03** Engineering workspace | ✅ Complete | Scan SSE, widget grid, tier guards, exports PDF/HTML/SARIF, Playwright E2E |
| **P-04** Execution workspace | ✅ Complete | Fix queue, timeline, validation, SSE jobs, Engineering→Execution bridge, E2E |
| **P-05** Knowledge workspace | **IN PROGRESS** | Wave 1 ✅ · Wave 2 ✅ (local) · Wave 3 ◻ not started |

**Current overall readiness (live dashboard):** ~84% honest production readiness; Frontend 88% → P-05 target 92%; Integration 72% → target 78%.

**Open blockers (non-P0 for P-05):** ~4,541 Ruff issues (P-06 burn-down); PyPI still Alpha classifier (P-10).

---

## 4. What Cursor Composer built — by sprint (detail)

### 4.1 P-00 — CI truth & repository alignment

- Master production sprint plan v1.4
- Release gate definition, capability audit, GA packaging policy
- Makefile `uv run` standardization
- Test gate path expansion (`scripts/ci/test-gate-paths.txt`)
- `docs/enterprise/sales` compatibility symlink (RFP/procurement gates)
- Nightly full-suite workflow
- **Recent (2026-07):** Devex BFF routes wired (`/api/workspace/repos`, static export for `/execution`, SSO stub); test-gate green on `origin/dev`

### 4.2 P-01 — Venruk Design System (VDS)

- Full token set: `vds/tokens/index.ts`, `materials.css`
- Primitives: Button, Card, Table, Dialog, Drawer, Tabs, Tooltip, etc.
- Themes: obsidian-glass, dark, executive-paper, high-contrast, venruk brand
- Motion system, no-flash theme bootstrap, `/vds-preview` route
- Lucide icons standard; WCAG axe fixtures

### 4.3 P-02 — Platform shell

- `WorkspaceShell.tsx` + 6 workspace routes (static export)
- Auth provider, login/callback, OIDC staging redirect (`sso_routes.py`)
- Org switcher, breadcrumbs, command palette (≥15 actions), global search
- Notifications panel + `/api/workspace/notifications`
- Integration smoke: `test_platform_shell_smoke.py`

### 4.4 P-03 — Engineering workspace (daily driver)

- Scan progress SSE: `useScanEvents.ts`, `ScanProgressPanel.tsx`
- Engineering sub-nav, PR review panel, repository selector
- Virtualized widget grid, widget tier permission guards
- Finding detail drawer + Decision Queue wiring
- Export PDF/HTML/SARIF from BFF
- Clean URL static serve (`face_static.py`)
- Playwright E2E: `e2e/engineering-dashboard.spec.ts` (4 tests)
- Integration smokes: `test_engineering_*`

### 4.5 P-04 — Execution workspace (Understand → Execute)

**Wave 1:** Execution panel, remediation queue, fix suggestion cards, approve/reject/defer, integration smoke.

**Wave 2:**

- Execution timeline + validation panels
- Job SSE + poll fallback (`useExecutionJobEvents.ts`, `realtime.py`)
- Fix agent BFF parity (`product_routes.py`)
- **G-17 partial:** Engineering Decision Queue “Fix now” → `/execution` bridge
- Playwright E2E: `e2e/execution-workspace.spec.ts`

**Deferred to P-05:** M019 `/findings/:id` full page (drawer + bridge exist today).

### 4.6 P-05 Wave 1 — Organization + Knowledge shell ✅

| ID | Deliverable | Key files |
|----|-------------|-----------|
| K-01 | Organization portfolio | `OrganizationWorkspacePanel.tsx`, fleet BFF |
| K-02 | `/organization/projects` | `app/organization/projects/page.tsx` |
| K-03 | Project overview | `OrganizationProjectOverviewPanel.tsx` |
| K-04 | People & teams | `OrganizationPeoplePanel.tsx` |
| K-05 | Reports | `OrganizationReportsPanel.tsx` |
| K-06 | Scan history | `OrganizationProjectScansPanel.tsx` |
| K-07 | Knowledge home | `KnowledgeWorkspacePanel.tsx` |
| K-08 | Customer segment | `useCustomerSegment.ts`, Option C two-column sidebar |
| K-09 | Integration smoke | `test_organization_knowledge_smoke.py` (14 tests) |

**Shell UX shipped:** Option C sidebar (engineering/org modes in column 2); profile menu top-right.

### 4.7 P-05 Wave 2 — Diagram Generator (G-25) ✅ *(local, commit pending)*

**Problem solved:** M004 “dependency graph” was a **PanelList placeholder** with hotspot files, not real module edges.

**Architecture (G-25):**

```
ImportGraph (scan artifact)
    └─► DiagramGenerator → DiagramSpec (kind, nodes, edges, mermaid)
         ├─► knowledge_objects.py (component topology for PC-07)
         ├─► batch_b.py → dependency_graph_dto() on repository view BFF
         ├─► DependencyGraphCanvas.tsx (M004 lens tabs + SVG)
         └─► venruk graph --kind dependency|architecture|security -f json|mermaid
```

| ID | Deliverable | Status | Evidence |
|----|-------------|--------|----------|
| DG-01 | `DiagramGenerator` + `DiagramSpec` | ✅ | `product/knowledge/diagram_generator.py` |
| DG-02 | Kinds: architecture, dependency, security | ✅ | `PHASE1_DIAGRAM_KINDS`, mermaid + JSON |
| DG-05 | BFF repository payloads | ✅ | `projections/batch_b.py`, `project_root` threaded via builder/coordinator |
| DG-04 | M004 interactive graph lenses | ✅ | `DependencyGraphCanvas.tsx`, `BatchBCWidgets.tsx` |
| DG-06 | ImportGraph → Knowledge Objects | ✅ | `knowledge_objects.py` |
| DG-07 | CLI `venruk graph --kind` | ✅ | `cli/commands/graph.py` |

**Tests:** `test_diagram_generator.py`, `test_repository_graph_lenses.py` — pass locally.

**G-25 phase 2 NOT done:** DG-03 (data/event/control flow kinds), DG-08–DG-11 (PNG/SVG render, EKPP templates, M027 embed, export toolbar).

---

## 5. What is planned but NOT built (master plan)

### 5.1 P-05 Wave 3 — **NOT STARTED** (explicit user instruction)

| ID | Deliverable | Mock |
|----|-------------|------|
| K-10 | Onboarding wizard | M023 |
| K-11 | Notifications center page | M025 |
| K-12 | Copilot chat panel | M035 |
| K-13 | `/findings/:id` full page | M019 |
| K-14 | Blueprint + passport drill-downs | M027, M028 |
| K-15 | Face modes: Executive, Trends, Benchmarks | M005–M006, M018, M029 |
| K-16 | Command palette overlay polish | M024 |
| K-17 | Playwright E2E (org + knowledge + M004) | — |

### 5.2 P-05 Wave 0 (theme) — partial

T-01, T-02 done; T-03…T-05 (`useMotionSignal`, card mixins, token audit CI) planned.

### 5.3 Remaining sprints (P-06 → P-10)

| Sprint | Focus |
|--------|-------|
| **P-06** Backend hardening | Postgres indexes, billing + entitlements live, OIDC/JWKS production, worker, suppressions API, Ruff burn-down |
| **P-07** Cloud platform | Metrics/tracing/alerting, air-gap bundle |
| **P-08** Enterprise operations | Settings admin (integrations, billing, RBAC, audit, SSO, webhooks), GitHub App GA (PR-01), compliance mode |
| **P-09** Launch readiness | VDS themes Editor Gray + Executive Hybrid, visual regression vs all 39 mocks, responsive, polish |
| **P-10** General Availability | PyPI Production classifier, release playbook, zero P0 debt |

### 5.4 Parallel market tracks (pre-GA)

**PR Velocity (PR-01…PR-05)** — Greptile table stakes:

- PR-01: GitHub App GA (P-08)
- PR-02: Review agent v1 (P-03/P-05)
- PR-03: PR Sandbox MVP (P-06/P-08)
- PR-04: Fix-on-PR (P-04 + PR-03)
- PR-05: PR policy UX (P-06/P-08)

**Platform Velocity (PV-01…PV-05)** — moat vs point tools:

- PV-01: Portfolio PR intelligence (fleet impact in PR comments)
- PV-02: Fix-with-validation proof
- PV-03: Outcome learning loop (accept/ignore/defer → PC-08)
- PV-04: Executive artifact triggers (auto passport/blueprint)
- PV-05: Local/cloud unity

**Post-GA:** Developer Product OS (DPO-01…DPO-11) — drift, sprint plans, structure generator; **not GA-blocking**.

---

## 6. Gap closure map (selected)

| Gap | Description | Sprint | Cursor status |
|-----|-------------|--------|---------------|
| G-01 | Full test suite green | P-00 | ✅ |
| G-08 | Dashboard 39 mocks complete | P-02…P-09 | ~18/39 surfaces with real UI; rest planned |
| G-16 | Org sub-routes | P-05 | ✅ Wave 1 |
| G-17 | Finding detail + Execution bridge | P-04/P-05 | Bridge ✅; full M019 page → Wave 3 |
| G-18 | Trends, Benchmarks, Copilot chat | P-05/P-06 | ◻ Wave 3 / P-06 |
| G-22 | Onboarding wizard | P-05/P-09 | ◻ Wave 3 |
| G-25 | Diagram Generator + M004 lenses | P-05 | ✅ Wave 2 phase 1; phase 2 deferred |
| G-23 | PR Velocity | PR-01…PR-05 | ◻ Mostly P-08 |
| G-05/G-06 | Billing + OIDC production | P-06/P-08 | Partial (stub OIDC, entitlements work local) |

---

## 7. Key module map (for navigation)

| Area | Path |
|------|------|
| CLI entry | `src/venruk/cli/` |
| Scanners / ImportGraph | `src/venruk/scanners/architecture/import_graph.py` |
| Intelligence store | `src/venruk/intelligence/` |
| Product programs | `src/venruk/product/` (execution, knowledge, learning, fix_agent) |
| Projections / BFF DTOs | `src/venruk/projections/` |
| Dashboard API | `src/venruk/dashboard/routes/` |
| Face frontend | `src/venruk/dashboard/web/` |
| VDS | `web/src/vds/` |
| Widgets | `web/src/components/widgets/batch-{a,bc}/` |
| Org panels | `web/src/components/organization/` |
| Execution panels | `web/src/components/execution/` |
| Mock registry | `docs/PRODUCTION_READINESS/FRONTEND/MOCK_REGISTRY.json` |
| Master plan | `docs/PRODUCTION_READINESS/99_MASTER_PRODUCTION_SPRINT_PLAN.md` |

---

## 8. What works today (verification commands)

```bash
# CI gate (on origin/dev)
make check
make test-gate

# Frontend static export
make face-build

# P-05 Wave 1 smoke
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q

# P-05 Wave 2 graph lenses
uv run pytest tests/unit/product/knowledge/test_diagram_generator.py -q
uv run pytest tests/integration/devex/test_repository_graph_lenses.py -q
uv run venruk graph . --kind dependency -f mermaid -o ~/deps.mmd

# P-04 execution
uv run pytest tests/integration/devex/test_execution_workspace_smoke.py -q

# P-03 engineering
uv run pytest tests/integration/devex/test_engineering_workspace_smoke.py -q
```

**E2E:** Engineering + execution Playwright specs exist; org/knowledge/M004 E2E planned for P-05 K-17.

---

## 9. Local uncommitted work (context for Fable)

Besides Wave 2, the workspace may contain **other local changes** not yet on `origin/dev`:

- Entitlements manifest + tier gate + frontend ghost features (MVP GA prep)
- Homepage/marketing mock redesign
- Various evidence JSON timestamp updates
- Large doc tree under `docs/PRODUCTION_READINESS/` (program docs, P-00…P-04 exit records)

**Only Wave 2 G-25 is being committed next** per explicit instruction; Wave 3 not started.

---

## 10. Competitive enhancement — where Fable can help

Given weekly competitor feature releases, highest-leverage gaps for **differentiation vs Greptile-class tools**:

1. **PR Velocity (G-23):** GitHub App install → Check + review < 3 min — table stakes for acquisition.
2. **Platform Velocity moat:** Portfolio-aware PR comments (PV-01), fix-with-proof on PR (PR-04), outcome learning (PV-03).
3. **Day-One loop:** P-05 Wave 3 onboarding (M023) + blueprint/passport (M027/M028) — closes 15-minute journey.
4. **G-25 phase 2:** Data/event/control flow diagrams + PNG/SVG export — executive-ready visuals competitors lack.
5. **Executive artifacts (PV-04):** Auto passport/blueprint on grade milestones — board/investor wedge.
6. **Knowledge publish (PC-07):** Draft → review → published artifact with embedded diagrams.

**Do not expand scope into:** Gen10/ADR-025 deferrals, SAML (post-GA), plugin marketplace UI (post-GA), Graphify as customer feature.

---

## 11. Document index (quick links)

- Master plan: [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md)
- Live status: [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md)
- P-05 scope: [P-05/SCOPE_GRAPH.md](./P-05/SCOPE_GRAPH.md)
- P-05 Wave 1 exit: [P-05/WAVE1_EXIT.md](./P-05/WAVE1_EXIT.md)
- P-05 Wave 2 exit: [P-05/WAVE2_EXIT.md](./P-05/WAVE2_EXIT.md)
- P-04 exit: [P-04/SPRINT_EXIT.md](./P-04/SPRINT_EXIT.md)
- Mock index: [FRONTEND/MOCK_REGISTRY_MAP.md](./FRONTEND/MOCK_REGISTRY_MAP.md)
- Gap matrix: [BUILD_STATUS_GAP_MATRIX.md](./BUILD_STATUS_GAP_MATRIX.md)
- Day-One journey: [07_DAY_ONE_CUSTOMER_JOURNEY.md](./07_DAY_ONE_CUSTOMER_JOURNEY.md)

---

**END — Report generated for Claude Fable handoff from Cursor Composer session, 2026-07-20.**
