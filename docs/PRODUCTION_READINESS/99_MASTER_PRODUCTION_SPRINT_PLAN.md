# ==============================================================================
# Venruk Master Production Sprint Plan
# Canonical Engineering Execution Roadmap — Today → General Availability
# ==============================================================================

Version: 1.4  
Status: **ACTIVE** — sole execution roadmap until GA  
Owner: Lead Staff Engineer / Platform Engineering  
Classification: Production Execution  
Date: 2026-07-14  
**Updated:** 2026-07-17 — Post-GA Developer Product OS track (DPO-01…DPO-11); P-05 G-25; PR/PV Velocity; Face UX (G-16…G-22)

---

## Authority & scope

VPAS is **complete** and **frozen**.  
Product Strategy is **complete** and **approved**.  
Production Readiness planning is **complete**.  
Architecture is **frozen**.

This document **transitions the program from planning to execution**.

| This plan **SHALL** | This plan **SHALL NOT** |
|---------------------|-------------------------|
| Coordinate all engineering until GA | Redesign VPAS |
| Complete existing capabilities | Modify VPAS |
| Reuse existing repository modules | Create new product capabilities |
| Group work by **customer value** | Group work by document folders |
| Produce deployable milestones every sprint | Introduce Gen10 or duplicate runtimes |
| Close build gaps and production debt | Expand roadmap beyond GA scope |

**Canonical inputs:**

- VPAS (`docs/architecture/06-Venruk_VPAS/`)
- Product Strategy (`docs/PRODUCT_STRATEGY/` via compatibility symlink)
- Production Readiness (`docs/PRODUCTION_READINESS/`) — sprint artifacts in `P-00/` … `P-10/` per [README](./README.md)
- Build & gap evidence (`docs/PRODUCTION_READINESS/BUILD_STATUS_GAP_MATRIX.md`)
- Frontend: `FRONTEND/02_FRONTEND_ARCHITECTURE.md`, `03_FRONTEND_DESIGN_SYSTEM.md`, `04_FRONTEND_IMPLEMENTATION_PLAN.md`, **`FRONTEND/VENRUK_FACE_UX_VISION.md`**, **`FRONTEND/MOCK_REGISTRY.json`** (39 dashboard mocks — build authority)
- Programs: `02_BACKEND_PROGRAM.md`, `03_CLOUD_PROGRAM.md`, `04_ENTERPRISE_PROGRAM.md`, `05_LAUNCH_PROGRAM.md`
- GA artifacts: `06_GA_CHECKLIST.md`, `07_DAY_ONE_CUSTOMER_JOURNEY.md`, `08_PRODUCT_POLISH_CHECKLIST.md`, `10_RELEASE_PLAYBOOK.md`
- GA coordination: `ROADMAP/00_GA_MASTER_EXECUTION_PLAN.md`
- Post-GA DPO: [`DEVELOPER_PRODUCT_OS.md`](./DEVELOPER_PRODUCT_OS.md) *(DPO-01…DPO-11 — after P-10)*
- Repository: `src/venruk/`, `tests/`, `deploy/`, `.github/workflows/`

**Execution ratio until GA:** ~90% implementation · ~5% bug fix/polish · ~5% planning/doc updates

---

## Executive summary

Venruk is an **engineering-capable platform** with **incomplete product shell**. Code breadth is high (~1,100+ `src/venruk` modules, 473 test files); production depth is uneven (98/116 ENG capabilities `partial`, PyPI Alpha, progressive CI only, billing/SSO/dashboard flows incomplete).

| Dimension | Today | GA target |
|-----------|------:|----------:|
| Architecture / VPAS | 100% frozen | Unchanged |
| Backend runtime | ~88% | 100% production-hardened |
| Frontend / experience | ~45% | 100% workspace-complete |
| Cloud / SaaS ops | ~60% | 100% deployable + observable |
| Enterprise ops | ~50% | 100% buyer-ready (OIDC path) |
| Launch readiness | ~35% | 100% public GA |
| Honest production readiness | ~65–70% | **100% — zero P0 debt** |

**Sprint calendar:** P-00 … P-10 · **~22–26 weeks** (2–3 weeks/sprint, parallel workstreams where noted)

**Sprint docs:** Each sprint's deliverables live in `docs/PRODUCTION_READINESS/P-XX/` (exit record, audits, policies). Root holds program-wide docs + [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md) only.

**North-star customer outcome (Day One):** Stranger → install → connect repo → first scan → first blueprint → dashboard delight **< 15 minutes** (`07_DAY_ONE_CUSTOMER_JOURNEY.md`).

**North-star PR outcome (PR Velocity):** Install GitHub App → open PR → Check + review comment **< 3 minutes** — competes with Greptile-style time-to-value without replacing the platform wedge.

**North-star moat outcome (Platform Velocity):** Customers stay for portfolio intelligence, fix-with-proof, outcome learning, executive artifacts, and local/cloud unity — capabilities point PR tools do not offer.

---

## Gap closure map

Every open item from `BUILD_STATUS_GAP_MATRIX.md` and the production readiness audit maps to exactly one sprint. **No orphan debt.**

| Gap ID | Source | Sprint | Closure action |
|--------|--------|--------|----------------|
| G-01 | Phase 0 | P-00 | Full test suite green; CI truth restored |
| G-02 | Phase 1 | P-00 | Progressive CLI disclosure finalized |
| G-03 | Phase 2 | P-06 | Domain-scoped policy engine |
| G-04 | Phase 3/5 | P-08, **PR-01…PR-05** | GitHub Checks / App productization + **PR Velocity** |
| G-05 | Phase 4 | P-06, P-08 | Live billing + entitlement enforcement |
| G-06 | Phase 4 | P-06, P-08 | Production OIDC/JWKS hardening |
| G-07 | Phase 4 | P-06 | Postgres index layer (`_postgres_indexes.py`) |
| G-08 | Phase 5 | P-02…P-05, **P-08**, **P-09** | Full dashboard / workspace completion per **`MOCK_REGISTRY.json`** (39 surfaces) |
| G-16 | Mock registry | P-05 | Organization sub-routes: `/organization/projects`, `/people`, `/reports`; project overview + scan history |
| G-17 | Mock registry | P-04, P-05 | Copilot finding detail `/findings/:id`; Engineering → Execution bridge |
| G-18 | Mock registry | P-05, P-06 | Face modes UI: Trends, Benchmarks; general Copilot chat panel `/copilot` |
| G-19 | Mock registry | P-06, P-08 | Governance BFF: policy editor UI, **suppression rules** API + `/settings/suppressions` |
| G-20 | Mock registry | P-08 | Settings admin surfaces: integrations hub, webhooks, API keys, billing, RBAC, audit, SSO |
| G-21 | Mock registry | P-09 | VDS themes **Editor Gray** + **Executive Hybrid**; mock fidelity + visual regression |
| G-22 | Mock registry | P-05, **P-09** | Onboarding wizard (`/onboarding` M023); motion + overlay polish in P-09 |
| G-23 | Market / PR | **PR-01…PR-05** | **PR Velocity** — bot install → review on next PR < 3 min; sandbox + fix-on-PR |
| G-24 | Market / moat | **PV-01…PV-05** | **Platform Velocity** — five moat leaps vs Greptile-class point tools |
| G-25 | EKPP / viz | **P-05** | **Diagram Generator + graph lens wiring** — M004 interactive lenses, real ImportGraph, `venruk graph --kind`, mermaid→PNG/SVG, EKPP flow blueprints |
| G-26 | Post-GA / DPO | **DPO-01…DPO-11** *(after P-10)* | **Developer Product OS** — market analysis, drift, sprint plans, structure generator, install welcome, memory surprises *(not GA-blocking)* |
| G-09 | Tech debt | P-00, P-06 | Ruff burn-down; gate-path cleanliness |
| G-10 | Packaging | P-00, P-10 | Alpha → Production PyPI classifier |
| G-11 | Observability | P-07 | Metrics/tracing/alerting pack |
| G-12 | Air-gap | P-07, P-10 | Signed offline release bundle |
| G-13 | SOC 2 Type II | P-09, P-10 | Observation completion + trust center (calendar) |
| G-14 | SAML | — | **Deferred post-GA** — OIDC-only GA stance documented |
| G-15 | Gen10 / ADR-025 deferrals | — | **Explicitly out of scope** until after GA |

---

## Face UX / Mock Registry — sprint allocation

**Authority:** [`FRONTEND/MOCK_REGISTRY.json`](./FRONTEND/MOCK_REGISTRY.json) + [`FRONTEND/VENRUK_FACE_UX_VISION.md`](./FRONTEND/VENRUK_FACE_UX_VISION.md).  
**Regenerate registry:** `uv run python scripts/engineering/build_mock_registry.py`

Every mock surface (M001–M039) maps to exactly one primary sprint. Gaps listed in `implementation_gaps` inside the registry are **scheduled below** — not orphan work.

| Registry gap | Primary sprint | Master-plan deliverable hook |
|--------------|----------------|----------------------------|
| **VDS:** `editor-gray`, `executive-hybrid` themes | **P-09** | Four-theme policy; `editor-gray.css`, hybrid sidebar override |
| **P-09 fidelity:** visual regression vs mock PNGs | **P-09** | Playwright screenshot baselines per `mock_asset` |
| **P-09 fidelity:** onboarding wizard overlay + animations | **P-05** route, **P-09** polish | `/onboarding` (M023); motion from registry `fidelity_notes` |
| **Routes:** command palette overlay, notifications center | **P-05** | M024 overlay; M025 `/notifications` |
| **Routes:** knowledge drill-downs (blueprint, passport) | **P-05** | M027, M028 |
| **Official mock index (M001–M039)** | **P-04 exit** | [MOCK_REGISTRY_MAP.md](./FRONTEND/MOCK_REGISTRY_MAP.md) |
| **Routes:** scan history per project | **P-03** | M016 `/organization/projects/:slug/scans` |
| **Face modes:** Platform ops (engineering) | **P-06** | M012 |
| **Responsive:** mobile/tablet spec | **P-09** | M039 |
| **Routes:** org projects, people, reports, project overview, scan history | **P-05** | Organization sub-router + drill-downs |
| **Routes:** `/findings/:id`, `/engineering/reviews`, `/copilot` | **P-04** W2, **P-05** | Copilot detail, PR review surface, chat panel |
| **Face modes:** Trends, Benchmarks, Compliance, Workflow (UI) | **P-05**, **P-08** | Face mode shells wired to BFF views |
| **BFF:** suppressions, marketplace UI, licensing/audit admin | **P-06**, **P-08** | BFF routes + Settings sub-pages |
| **BFF:** notifications | **P-02** ✓ | `/api/workspace/notifications` (align registry path) |
| **Execution:** timeline SSE, validation, E2E | **P-04** W2 | Closes Understand → Execute loop |
| **Segment nav:** `useCustomerSegment()` solo → org | **P-05** | Sidebar visibility + empty states per segment |
| **Diagram Generator + M004 graph lenses** | **P-05** | G-25; `DiagramGenerator` seam; ImportGraph → BFF; six lenses; replace `DependencyGraphWidget` placeholder |
| **Plugin marketplace UI** | **Post-GA** | M038; backend stub only at GA |

**Coverage rule:** No new dashboard route ships without a MOCK_REGISTRY entry and sprint owner.

### Mock → sprint index (M001–M039)

| Sprint | Mocks | Surfaces |
|--------|-------|----------|
| **P-02** | M001 | Home mission control |
| **P-03** | M002, M003, M016 | Engineering (Obsidian, Security mode), scan history |
| **P-04** | M008, M019, M020 | Execution workspace, finding detail, Workflow face mode |
| **P-05** | M004–M006, M009–M011, M013–M015, M018, M023–M029, M035 | Org drill-downs, Knowledge, face modes (Trends/Benchmarks/Repo/Executive), **M004 graph lenses (G-25)**, onboarding, notifications, copilot, PR reviews, command palette |
| **P-06** | M012, M022, M036 | Platform ops mode, policy editor, suppressions |
| **P-08** | M017, M021, M030–M034, M037 | Compliance mode, settings admin (integrations, billing, RBAC, audit, SSO, webhooks, API keys) |
| **P-09** | M007, M039 | Executive Hybrid theme reference, responsive spec, **visual regression vs all mock PNGs** |
| **post-GA** | M038 | Plugin marketplace |

---

## Market competitiveness — PR Velocity & Platform Velocity

**Positioning:** Do **not** sell Venruk as “another Greptile.” Greptile owns **AI PR review**. Venruk owns **engineering intelligence** (scan → understand → fix → document → learn). Both tracks run **in parallel** with P-03…P-09 until GA.

| Track | Goal | Customer promise |
|-------|------|------------------|
| **PR Velocity** (PR-01…PR-05) | Match Greptile **table stakes** on speed and PR UX | “Install bot → next PR reviewed in minutes” |
| **Platform Velocity** (PV-01…PV-05) | **Leap ahead** — moat Greptile cannot copy quickly | “Greptile reviews your diff; Venruk runs your engineering system” |

**Rule:** Ship PR Velocity for **acquisition** (PR-led deals). Ship Platform Velocity for **retention** (CTO/platform/security buyers). Both required before GA GTM.

### PR Velocity track (PR-01 … PR-05)

Closes **G-23** and accelerates **G-04**. Reuses existing modules — no new PC-* IDs.

| ID | Deliverable | Primary sprint | Key modules | Acceptance |
|----|-------------|----------------|-------------|------------|
| **PR-01** | **GitHub App GA** — `pull_request` webhook → delta scan → GitHub Check + PR comment | **P-08** | `integrations/github_app/`, `workflow/publish/github.py`, `cli/commands/ci.py` | Install App → open PR → Check + comment **< 3 min** P95 |
| **PR-02** | **Review agent v1** — graph/workspace context, confidence filter, high-signal comments only | **P-03**, **P-05** | `workflow/`, `copilot/`, `ai/reviewer.py`, `intelligence/` | ≤3 comments/PR avg on fixture repos; no style nitpicks by default |
| **PR-03** | **PR Sandbox MVP (TREX-lite)** — git worktree on PR head → detect tests → run in isolation → report in Check | **P-06**, **P-08** | `intelligence/fix_validation.py`, `intelligence/testing.py`, `worker run` | Sandbox test result on PR comment; teardown guaranteed |
| **PR-04** | **Fix-on-PR** — inline “Fix” → `FixValidationPipeline` → suggest patch → approve-gated apply / PR update | **P-04**, **PR-03** | `product/fix_agent/`, `product/execution/`, `fixes/` | Fix comment includes validation verdict (lint/tests/security) |
| **PR-05** | **PR policy UX** — strictness tiers, auto-approve low-risk PRs, `.venruk.yml` bot config (`@venruk`, triggerOnUpdates) | **P-06**, **P-08** | `governance/ci_policy.py`, `core/config.py` | Docs-only + grade A + zero security delta → optional auto-approve |

**PR Velocity dependencies:**

```
P-03 (scan + engineering context)
    └─► PR-02 Review agent
P-04 Wave 2 (execution bridge) ✓
    └─► PR-04 Fix-on-PR
P-06 (worker + hardening)
    └─► PR-03 Sandbox MVP
P-08 (enterprise + GitHub App)
    └─► PR-01 GitHub App GA
         ├─► PR-03 Sandbox
         ├─► PR-04 Fix-on-PR
         └─► PR-05 PR policy
```

**PR Velocity exit (G-23 closed):**

- [ ] Public GitHub App install path documented
- [ ] First PR on fresh install reviewed without CLI
- [ ] Sandbox test summary visible on PR
- [ ] At least one “Fix with validation proof” flow on PR
- [ ] Strictness + auto-approve config in `.venruk.yml`

---

### Platform Velocity track (PV-01 … PV-05)

Closes **G-24**. These are Venruk’s **moat** — why customers stay after trying the bot.

| ID | Deliverable | Primary sprint | Key modules | Why it beats point tools |
|----|-------------|----------------|-------------|--------------------------|
| **PV-01** | **Portfolio PR intelligence** — PR comment cites fleet impact (“touches 3 services; 2 had incidents”) | **P-05**, **P-08** | `fleet/`, `intelligence/`, `projections/` | Greptile is per-repo; Venruk is portfolio-aware |
| **PV-02** | **Fix with proof** — every fix suggestion embeds 4-level validation result in UI + PR comment | **P-04**, **PR-04** | `FixValidationPipeline`, execution validate | Comments vs **proven** patches |
| **PV-03** | **Outcome learning loop** — PR accept/ignore/defer feeds PC-08; “teams that ignored X had N regressions” | **P-06**, **P-05** | `product/learning/`, `trust/audit.py` | Learning from **outcomes**, not just comment style |
| **PV-04** | **Executive artifact triggers** — grade milestone → auto passport/blueprint snapshot + publish hook | **P-05**, **P-09** | `product/knowledge/`, `reports/` | Board/investor-ready output; no PR tool does this |
| **PV-05** | **Unified local + cloud** — same CLI/App behavior in air-gap (BYO LLM) and SaaS; profile flag only | **P-07**, **P-08**, **P-10** | `core/config.py`, `saas/`, `deploy/` | Regulated + startup with one product |

**Platform Velocity dependencies:**

```
PR-01…PR-04 (PR table stakes)
    └─► PV-02 Fix with proof (requires PR-04)
P-05 Knowledge + P-08 Fleet
    └─► PV-01 Portfolio PR intelligence
P-06 + PC-08 learning
    └─► PV-03 Outcome learning loop
P-05 + P-09 polish
    └─► PV-04 Executive artifact triggers
P-07 Cloud + P-10 GA
    └─► PV-05 Local/cloud unity sign-off
```

**Platform Velocity exit (G-24 closed):**

- [ ] PR comment shows fleet/portfolio context on multi-repo fixture
- [ ] Fix suggestions include validation proof block
- [ ] Learning API reflects at least one PR-driven outcome pattern
- [ ] Passport/blueprint auto-generated on grade threshold demo
- [ ] Air-gap install doc + SaaS install doc — same feature parity matrix

---

### Competitive messaging (do not change positioning)

| Say | Do not say |
|-----|------------|
| “Greptile reviews your PR. Venruk runs your engineering system.” | “Better AI code review than Greptile” |
| “Scan → decide → fix (proven) → document → learn” | “We also do PR review” |
| “Approve-gated AI — you decide, we audit” | “Auto-merge everything” |

**Lovability hooks (Platform Velocity + DDE):** Engineering Wrapped, passport for the board, Day-One blueprint, high-signal not noisy bot — scheduled in **P-05**, **P-09**, **PV-04**.

---

## Post-GA — Developer Product OS (DPO-01 … DPO-11)

**Schedule:** **After P-10 GA only.** Does **not** displace P-05…P-10 work. PR Velocity and Platform Velocity remain the pre-GA market tracks; DPO is the **solo-founder / greenfield SaaS** wedge.

**Reference template:** Venruk dogfoods this methodology today (VPAS freeze, gap matrix, master sprint plan, MOCK_REGISTRY, EKPP). External reference pack: [DEVELOPER_PRODUCT_OS.md](./DEVELOPER_PRODUCT_OS.md) — patterns validated on the **Moolox** venture doc suite (Founder Research Bible, CTO Review, MEP, Feature Registry, Authority Stack).

| Track | Goal | Customer promise |
|-------|------|------------------|
| **Developer Product OS** (DPO-01…DPO-11) | Help builders **start right and stay aligned** — before and during code | “Idea → frozen architecture → gap-closed sprint plan → clean repo structure → no drift” |

**Rule:** DPO targets **new developers and greenfield SaaS** (idea + prompts today). Existing-repo scan/fix remains core Venruk. Cross-sell: DPO for day 0, scan platform for day 30+.

### DPO track (DPO-01 … DPO-11)

Closes **G-26** (post-GA). Extends PC-07 EKPP, PC-08 learning, and presentation — **no new PC-* until post-GA program approval**.

| ID | Deliverable | Key modules / artifacts | CLI / UX | Acceptance |
|----|-------------|---------------------------|----------|------------|
| **DPO-01** | **SaaS baseline gap catalog** — auth, billing, tenant, observability, CI checklist vs repo | `product/knowledge/coverage.py`, new `product/dpo/baseline_catalog.json` | `venruk product gaps [PATH]` | Gap report lists ≥10 baseline items with sprint suggestion |
| **DPO-02** | **Market + competitor analysis** — competitor matrix, wedge, moat horizon (“5-year ahead” hints) | EKPP reports + research agent seam | `venruk analyze market [--competitors a,b]` | Markdown + JSON artifact in `.venruk/knowledge/` |
| **DPO-03** | **Architecture freeze pack** — ADR-001, boundary rules, import law, BFF contract, **Authority Stack** doc | `governance/`, templates from VPAS-lite export | `venruk architecture freeze [PATH]` | `docs/ARCHITECTURE/AUTHORITY_STACK.md` + ADR folder generated |
| **DPO-04** | **Drift detector** — repo vs declared layers (ImportGraph + policy) → CI Check | `scanners/architecture/import_graph.py`, `governance/ci_policy.py` | `venruk drift check [PATH]` | CI fails on boundary violation with fix hint |
| **DPO-05** | **Gap matrix + sprint plan generator** — G-xx closure map + P-xx style plan from gaps (Moolox MEP pattern) | Template engine over gap JSON | `venruk plan generate [--weeks N]` | `docs/SPRINT_PLAN.md` + `gaps.json` regenerated from scan |
| **DPO-06** | **Mock → registry pipeline** — PNG/Figma description → route + component registry (MOCK_REGISTRY shape) | `scripts/engineering/build_mock_registry.py`, vision ingest | `venruk registry from-image FILE [--route /path]` | Valid registry JSON + sprint owner per surface |
| **DPO-07** | **Integration cookbook** — stack fingerprint → BFF/auth/billing wiring suggestions | `intelligence/` stack detect, doc templates | `venruk cookbook [PATH]` | Cookbook MD for detected stack (Next+FastAPI, etc.) |
| **DPO-08** | **Project structure generator** — high-level (modules/layers) + low-level (folders, packages, boundaries) | ImportGraph + VPAS layer rules + clean layout templates | `venruk structure suggest [PATH]` · `venruk structure init [--profile saas\|lib\|monorepo]` | Suggested tree + optional scaffold; no destructive writes without `--apply` |
| **DPO-09** | **Program document metadata standard** — author, owner, description, version, status headers on all program `.md` files | `scripts/engineering/validate_program_docs.py` | `venruk docs lint [PATH]` · `venruk docs header --fix` | All `docs/PRODUCTION_READINESS/**/*.md` pass header schema |
| **DPO-10** | **Engineering memory surprises** — timeline flashbacks (“1 year ago you fixed X”), dashboard toast / CLI delight | `intelligence/memory/`, `product/learning/`, passport timeline | `venruk memory surprises [PATH]` · auto on dashboard login (opt-in) | Surprise event when snapshot ≥365d old with material change |
| **DPO-11** | **Install welcome experience** — liteLLM-style illustrated welcome card: repo name, Venruk version, next commands, doc map | `cli/output/console.py`, Rich/HTML banner assets | First `venruk` invocation per machine · `venruk welcome [--plain]` | ASCII/Unicode art + version + 3 suggested next steps |

**DPO dependency order:**

```
P-10 GA declared
    └─► DPO-01 SaaS baseline catalog
         ├─► DPO-02 Market analysis
         ├─► DPO-03 Architecture freeze pack
         ├─► DPO-04 Drift detector (needs DPO-03 boundaries)
         ├─► DPO-05 Sprint plan generator (needs DPO-01 gaps)
         ├─► DPO-06 Mock → registry
         ├─► DPO-07 Integration cookbook
         ├─► DPO-08 Project structure generator
         ├─► DPO-09 Program doc headers
         ├─► DPO-10 Memory surprises (needs PC-08 + timeline store)
         └─► DPO-11 Install welcome (CLI presentation; independent)
```

**DPO exit (G-26 closed):**

- [ ] Greenfield fixture: `venruk product init` → market brief + gap matrix + sprint plan + AUTHORITY_STACK in `< 60 min`
- [ ] `venruk structure suggest` produces high-level layer diagram + low-level folder tree
- [ ] `venruk drift check` blocks CI on import-law violation
- [ ] First `venruk` on fresh install shows welcome card with version + repo context
- [ ] Opt-in memory surprise fires on 1-year-old resolved finding (dashboard toast or CLI)
- [ ] `venruk docs lint` passes on Venruk program docs (DPO-09 dogfood)

**GA optional thin slice (P-09 only, does not expand scope):** plain-text `venruk --help` banner with version + docs URL — full **DPO-11** illustration remains post-GA.

### Proposed Venruk commands (DPO + existing)

| Command | Track | Purpose |
|---------|-------|---------|
| `venruk product init [PATH]` | DPO | Onboarding pack for greenfield: gaps + plan + freeze doc stub |
| `venruk product gaps [PATH]` | DPO-01 | SaaS baseline gap report |
| `venruk analyze market [PATH]` | DPO-02 | Competitor + moat horizon report |
| `venruk architecture freeze [PATH]` | DPO-03 | Authority stack + ADR scaffold |
| `venruk drift check [PATH]` | DPO-04 | Architecture drift vs declared boundaries |
| `venruk plan generate [PATH]` | DPO-05 | Gap matrix + sprint plan markdown |
| `venruk registry from-image FILE` | DPO-06 | Mock PNG → registry JSON |
| `venruk cookbook [PATH]` | DPO-07 | Stack-specific integration guide |
| `venruk structure suggest [PATH]` | DPO-08 | High + low level structure recommendation |
| `venruk structure init [PATH]` | DPO-08 | Scaffold folders/packages (`--apply` gated) |
| `venruk docs lint [PATH]` | DPO-09 | Program file header validation |
| `venruk docs header --fix` | DPO-09 | Add/normalize author/description headers |
| `venruk memory surprises [PATH]` | DPO-10 | List/dispatch timeline delight events |
| `venruk welcome` | DPO-11 | Show install welcome card on demand |
| `venruk onboard [PATH]` | PC-07 *(exists)* | Passport + blueprint + report + publish |
| `venruk blueprint …` / `venruk graph …` | PC-07 / scan *(exists)* | Knowledge + topology |

**Moolox patterns adopted (reference only, not copied):** multi-part bibles with master indices; 16-field feature registry; MEP 8-doc execution suite; CTO Review → Authority Stack; PROGRESS_TRACKER; golden-path journey spec. See [DEVELOPER_PRODUCT_OS.md](./DEVELOPER_PRODUCT_OS.md).

---

## Sprint dependency graph

```
P-00 Repository Alignment
 │
 ├─► P-01 Design System Foundation
 │        │
 │        └─► P-02 Engineering Experience Platform
 │                 │
 │                 ├─► P-03 Engineering Workspace
 │                 ├─► P-04 Execution Workspace
 │                 └─► P-05 Knowledge Workspace
 │
 ├─► P-06 Backend Production Hardening (parallel from P-01)
 │
 ├─► P-07 Cloud Platform (depends P-06 baseline)
 │
 ├─► P-08 Enterprise Operations (depends P-06, P-07)
 │        │
 │        └─► PR Velocity PR-01…PR-05 (parallel — GitHub App GTM wedge)
 │                 └─► feeds PV-02 Fix with proof
 │
 ├─► P-05 Knowledge + P-08 Fleet
 │        └─► Platform Velocity PV-01, PV-04
 │
 ├─► P-06 + learning seam
 │        └─► Platform Velocity PV-03
 │
 └─► P-09 Launch Readiness (depends P-03…P-08 + PR/PV exit criteria)
          │
          └─► P-10 General Availability
               └─► Platform Velocity PV-05 local/cloud sign-off
                    │
                    └─► **Post-GA: Developer Product OS DPO-01…DPO-11** (G-26)
```

---

# Sprint P-00 — Repository Alignment

**Status:** **COMPLETE** (2026-07-14) — see [P-00/SPRINT_EXIT.md](./P-00/SPRINT_EXIT.md)

## Sprint goal

Establish a **truthful engineering baseline** so every subsequent sprint ships on verified, release-grade foundations.

## Purpose

Close governance and CI gaps (G-01, G-02, G-09, G-10). Align repository state with frozen architecture. No feature work — only **alignment, debt visibility, and release definition**.

## Repository modules

| Module | Path | Role |
|--------|------|------|
| CI gate | `scripts/ci/test-gate-paths.txt`, `Makefile` | Progressive → full-suite path |
| Excluded tests register | `docs/engineering/EXCLUDED_TESTS.md` | Debt tracking |
| Tech debt | `docs/engineering/TECHNICAL_DEBT.md`, `TECH_DEBT_DASHBOARD.*` | Burn-down baseline |
| Packaging | `pyproject.toml`, `docs/engineering/PACKAGING.md` | GA classifier policy |
| Capability registry | `src/venruk/platform/eng_capability_catalog.py` | Status audit (no VPAS edits) |
| Product registry | `src/venruk/product/registry.py` | PC-* depth inventory |
| PR learning | `docs/engineering/pr_issue_learning_dataset.json` | CI fix patterns |
| Workflows | `.github/workflows/venruk-check.yml`, `production-release.yml` | CI/release truth |
| Product guide | `docs/VENRUK_COMPLETE_PRODUCT_GUIDE.md` | Single onboarding reference |

## Current status (exit)

| Area | Status |
|------|--------|
| Gate tests | **234 paths** green on PR; ~473 modules total |
| Full suite | **`pytest tests/` green** — 1555 passed in gate; 2 xfail expected |
| PR gate | **`make check` green** |
| Nightly | `venruk-check-full-nightly.yml` — tests pass; lint fails (~4541 Ruff) until P-06 |
| Package | `0.2.0` Alpha classifier (GA policy drafted) |
| Tech debt | ~4,541 Ruff issues — burn-down → P-06 |
| Capability truth | Audit complete — 12 implemented · 98 partial · 8 missing (Gen10) |

## Dependencies

None — **first sprint**.

## Deliverables

1. **`make check-full` green** on `main` (or documented burn-down plan with weekly expansion of gate paths)
2. Nightly full-suite CI workflow with failure alerts
3. Release definition doc update: `make check` vs `make check-full` vs GA release gate
4. Capability/partials audit spreadsheet — every `partial` ENG-* mapped to P-01…P-10 (no new IDs)
5. PyPI GA packaging policy draft (Beta → Production classifier criteria)
6. Re-enable first tranche of excluded tests into `test-gate-paths.txt`
7. `BUILD_STATUS_GAP_MATRIX.md` living row: Phase 0 → target 100%

## Acceptance criteria

- [x] `pytest tests/` passes locally and on nightly CI
- [x] Zero silent test exclusions (every exclusion has `EXCLUDED_TESTS.md` row)
- [x] `eng_capability_catalog.py` audit complete — no undocumented `partial`
- [x] Release workflow documents which gate blocks GA tags
- [ ] Tech debt dashboard regenerated; MRP-08 burn-down target set (deferred — lint burn-down P-06)
- [x] No VPAS document modified
- [x] No new ENG-* or PC-* capabilities registered

## Testing

- Run `make check-full`
- Run `make tech-debt-dashboard`
- Run `make validate-pr-learning`
- Verify `production-release.yml` smoke path against current `main`
- Gate tests: expand `scripts/ci/test-gate-paths.txt` by ≥20 paths

## Estimated duration

**2 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Full suite reveals latent failures | Fix-or-defer matrix; expand gate incrementally |
| Scope creep into feature work | Hard rule: alignment only |
| False confidence from gate-only green | Nightly full suite mandatory |

## Exit criteria

✓ Engineering baseline is **honest**  
✓ Every open test exclusion has owner + milestone  
✓ GA release gate defined  
✓ **Customer value:** Contributors can trust CI; first design-partner deploy uses verified artifact

---

# Sprint P-01 — Design System Foundation

## Sprint goal

Ship a **production-grade Venruk Design System (VDS)** that every workspace inherits — tokens, primitives, themes, motion, and accessibility baseline.

## Purpose

Implement `FRONTEND/03_FRONTEND_DESIGN_SYSTEM.md` and `08_DESIGN_SYSTEM.md` atop existing `dashboard/web/src/vds/`. Foundation for all Face workspaces.

## Repository modules

| Module | Path |
|--------|------|
| VDS themes | `src/venruk/dashboard/web/src/vds/themes/` |
| Design tokens | `src/venruk/dashboard/web/src/vds/tokens/` |
| VDS components | `src/venruk/dashboard/web/src/vds/components/` |
| Global styles | `src/venruk/dashboard/web/src/app/globals.css` |
| Theme provider | `src/venruk/dashboard/web/src/vds/themes/ThemeProvider.tsx` |
| Sidebar / chrome | `src/venruk/dashboard/web/src/components/Sidebar.tsx` |
| Static build | `src/venruk/dashboard/web/package.json` → `frontend/` |

## Current status

| Area | Status |
|------|--------|
| Themes | Obsidian Glass, Executive Paper implemented; **Editor Gray** + **Executive Hybrid** scheduled **P-09** (M007) |
| Tokens | Partial — `vds/tokens/index.ts` exists |
| Components | TrustBadge, ConfidenceBadge, EvidenceBadge — partial set |
| Typography / spacing | Documented; not fully tokenized |
| WCAG | Partial aria; no audit |
| Question-first widget copy | Documented; inconsistent in widgets |

## Dependencies

**P-00** (build pipeline for frontend verified)

## Deliverables

1. Complete token set: color, typography, spacing, radius, elevation, motion (`vds/tokens/`)
2. Primitive library: Button, Input, Card, Table, Tabs, Badge, Dialog, Drawer, Toast, Tooltip, Skeleton
3. Theme switcher production-ready (persist preference, no flash)
4. **Four-theme baseline** per `VENRUK_FACE_UX_VISION.md`: Obsidian Glass (default), Executive Paper, Editor Gray, Executive Hybrid — P-01 ships Obsidian + Executive; **Editor Gray + Hybrid completed in P-09** (G-21)
5. Motion system: loading, thinking, execution, completion (no decorative animation)
6. Empty-state and error-state templates (educational, never blank)
7. Icon standard: Lucide only; no emoji in production UI
8. VDS usage guide in `docs/PRODUCTION_READINESS/08_DESIGN_SYSTEM.md` (filled from implementation)
9. Built static export committed to `dashboard/frontend/`
10. **`MOCK_REGISTRY.json` alignment:** token names and component IDs match registry `vds` fields for M001 shell

## Acceptance criteria

- [ ] All primitives used by at least one Storybook-style fixture page or `/vds-preview` route
- [ ] WCAG AA contrast on primary surfaces (automated axe check in CI)
- [ ] Theme switch without layout shift
- [ ] 8-point grid enforced via tokens
- [ ] Widgets use question-first headings where applicable
- [ ] `npm run build` in `dashboard/web` succeeds; dashboard serves built assets
- [ ] No new workspace features — design foundation only

## Testing

- `npm run build` + `npm run lint` in `dashboard/web`
- Visual regression spot-check: Sidebar, CommandPalette, 3 widget cards
- axe-core or eslint-plugin-jsx-a11y on shell components
- `venruk dashboard` smoke — theme persists across reload

## Estimated duration

**2 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Theme drift vs existing widgets | Migrate shell first; widget migration in P-02…P-05 |
| Face agreement v1.3 unsigned | Implement against frozen `FRONTEND/02_FRONTEND_ARCHITECTURE.md` |

## Exit criteria

✓ VDS is the **single visual authority**  
✓ **Customer value:** Dashboard chrome feels premium and consistent on first open

---

# Sprint P-02 — Engineering Experience Platform

## Sprint goal

Deliver the **Engineering Experience Platform shell** — navigation, layouts, auth entry, command palette, search scaffold, and workspace routing.

## Purpose

Implement the platform layer from `FRONTEND/02_FRONTEND_ARCHITECTURE.md` (FE-01 + FE-02 scope). Users can log in, navigate workspaces, and invoke commands — even before deep workspace content ships.

## Repository modules

| Module | Path |
|--------|------|
| Workspace shell | `src/venruk/dashboard/web/src/components/WorkspaceShell.tsx` |
| View routes | `src/venruk/dashboard/web/src/lib/view-routes.ts` |
| Command palette | `src/venruk/dashboard/web/src/components/CommandPalette.tsx` |
| BFF client | `src/venruk/dashboard/web/src/lib/v1-api.ts`, `bff-fetch.ts` |
| SSE | `src/venruk/dashboard/web/src/lib/hooks/useWorkspaceSse.ts` |
| Dashboard server | `src/venruk/dashboard/server.py`, `v1_routes.py` |
| Experience coord. | `src/venruk/experience/` (coordinator, navigation, search) |
| Face service | `src/venruk/app/face_service.py` |
| SSO routes | `src/venruk/saas/` (OIDC staging path) |

## Current status

| Area | Status |
|------|--------|
| WorkspaceShell | Implemented — partial polish |
| Routes | `/engineering`, `/execution`, `/knowledge` scaffolded |
| Command palette | Implemented — partial command coverage |
| Auth UI | Missing end-to-end login flow in dashboard |
| Global search | Not implemented |
| Org switcher | Missing |
| Notifications | `dashboard/notify_routes.py` — API exists; UI partial |
| Home briefing | Not production-complete |

## Dependencies

**P-01** (VDS primitives for shell)

## Deliverables

1. Global layout: sidebar, top bar, workspace header, context breadcrumbs
2. Route map complete: `/`, `/engineering`, `/execution`, `/knowledge`, `/organization`, `/settings`
3. OIDC login/logout UI wired to `saas/` (staging IdP; production profile flags)
4. Organization switcher (multi-tenant context in UI)
5. Command palette: navigation, scan trigger, export, workspace switch commands
6. Global search scaffold (repos, sessions, commands — data from BFF)
7. Home workspace: engineering briefing, recent sessions, quick actions, notifications feed
8. Permission-aware rendering (hide actions user cannot perform)
9. CSP / XSS guards per frontend architecture security section
10. Deep links stable across workspaces

## Acceptance criteria

- [ ] User completes OIDC login → lands in Home workspace < 30s
- [ ] All six workspace routes render without placeholder "TODO" chrome
- [ ] Command palette opens via ⌘K; ≥15 commands functional
- [ ] Organization switch updates BFF context and refreshes data
- [ ] SSE notifications appear in shell within 5s of backend event
- [ ] Keyboard navigation works for sidebar + command palette
- [ ] Scan can be **initiated from UI** (API job enqueue — not CLI-only)
- [ ] Dashboard load < 2s on warm cache (per GA metrics)

## Testing

- Playwright or integration smoke: login → home → navigate 3 workspaces
- `tests/integration/devex/` expanded for dashboard routes
- `tests/unit/trust/test_sso_security_review_mrp14.py` remains green
- Manual: Day-One journey minutes 0–12 (discover → install → account → connect repo)

## Estimated duration

**3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Auth complexity | OIDC-only for GA; SAML deferred with documented stance |
| BFF/API mismatch | Contract tests against `openapi_v1.json` |

## Exit criteria

✓ Platform shell is **navigable and authenticated**  
✓ **Customer value:** User orients in Venruk without reading docs

---

# Sprint P-03 — Engineering Workspace

## Sprint goal

Complete the **Engineering Workspace** — repository intelligence, security, architecture, quality, and PR review surfaces.

## Purpose

FE-03 scope. Customer can understand repository health and act on findings from the primary engineering view.

## Repository modules

| Module | Path |
|--------|------|
| Engineering widgets | `dashboard/web/src/components/widgets/batch-a/`, `batch-bc/` |
| Projections | `src/venruk/projections/` |
| Workspace service | `src/venruk/app/workspace_service.py`, `workspace/` |
| Scanners | `src/venruk/scanners/` |
| Intelligence | `src/venruk/intelligence/` |
| BFF workspace routes | `src/venruk/dashboard/workspace_routes.py` (or v1 module) |
| Reports | `src/venruk/reports/` |

## Current status

| Area | Status |
|------|--------|
| Widgets | 40+ widgets exist; uneven polish and data binding |
| Scan results in UI | Partial — CLI-primary today |
| PR review | Copilot integration exists; UI incomplete |
| Security/architecture views | Widget shells present |
| Repository home | FE-08 overlap — basic only |

## Dependencies

**P-02** (shell, auth, routing)

## Deliverables

1. Engineering workspace pages: Repositories, PR Reviews, Security, Architecture, Quality
2. Widget grid with lazy loading and virtualization for large repos
3. Scan progress UI: queued → running → complete with streaming updates
4. Finding drill-down: severity, evidence, file location, remediation link
5. PR review panel wired to copilot `/copilot/ask` and store findings
6. Repository selector and recent repos list
7. Export triggers: SARIF, HTML report from UI
8. Empty/loading/error states per VDS for every engineering widget
9. Repository timeline stub (feeds P-05 passport)
10. **Mock registry (M002, M003, M016):** Security face mode shell; project scan history at `/organization/projects/:slug/scans`

## Acceptance criteria

- [ ] Day-One: first scan completes with visible progress (minute 15)
- [ ] Security and architecture widgets show real store data post-scan
- [ ] PR review widget returns copilot answer with citations
- [ ] No widget shows lorem ipsum or hardcoded demo data in production mode
- [ ] Export produces downloadable artifact
- [ ] Engineering workspace responsive ≥1280px and usable at 1024px
- [ ] Widget permission guards enforced
- [ ] Scan history page (M016) lists past runs for a project with drill-down to findings

## Testing

- `tests/unit/app/test_workspace_service.py`
- `tests/unit/scanners/test_large_fixture_seeded.py`
- `tests/integration/test_orchestrator_workspace_parity.py`
- E2E: `venruk scan .` → refresh dashboard → widgets populated
- Performance: widget load < 500ms P95 with warm store

## Estimated duration

**3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Widget sprawl | Prioritize Day-One journey widgets first |
| Large repo perf | Virtualization + pagination |

## Exit criteria

✓ Engineering workspace is **daily-driver usable**  
✓ **Customer value:** Engineer answers "what needs attention?" without CLI

---

# Sprint P-04 — Execution Workspace

## Sprint goal

Complete the **Execution Workspace** — assisted fix, validation, confidence, and execution timeline.

## Purpose

FE-04 scope + PC-03 (Fix Agent) + PC-06 (Execution Program) presentation depth. Closes **Understand → Execute** loop.

## Repository modules

| Module | Path |
|--------|------|
| Execution product | `src/venruk/product/execution/` |
| Fix agent | `src/venruk/product/fix_agent/` |
| Autonomous engine | `src/venruk/autonomous/` |
| Fixes | `src/venruk/fixes/` |
| Workflow | `src/venruk/workflow/` |
| Job orchestrator | `src/venruk/app/job_orchestrator.py` |
| BFF execution routes | `src/venruk/dashboard/` execution route module |
| Copilot | `src/venruk/copilot/` |

## Current status

| Area | Status |
|------|--------|
| Execution runtime | Modules exist; UI thin |
| Fix agent | Registered `partial` |
| Approve-gated autonomous | Implemented in CLI; dashboard approval UI incomplete |
| Execution timeline | Not production UI |
| Confidence display | Badges exist in VDS; not wired everywhere |

## Dependencies

**P-02**, **P-03** (context from engineering findings)

## Deliverables

1. Execution workspace layout: queue, timeline, detail panel
2. Fix suggestion cards with confidence, evidence, diff preview
3. Approve / reject / defer workflow (human-in-the-loop)
4. Validation status: tests, policy, scanner re-check
5. Execution job status via SSE + polling fallback
6. CLI parity: actions available in UI match `venruk execute` / `venruk autonomous`
7. Error recovery UX: failed job → retry → support correlation ID
8. PC-06 facade routes exposed in BFF with OpenAPI documentation
9. **Wave 2 (G-17):** Engineering → Execution bridge — "Fix now" from Decision Queue opens `/execution` with finding context
10. **Mock registry (M008, M019, M020):** Execution workspace layout; Copilot finding detail at `/findings/:id`; Workflow face mode on `/engineering`
11. Playwright E2E: finding → fix suggestion → approve → timeline complete

## Acceptance criteria

- [x] Execution timeline shows job lifecycle with timestamps
- [x] Confidence badge on every AI-suggested action
- [x] Rejected fixes do not mutate repository without explicit approval
- [x] `tests/unit/product/test_execution_*` green
- [x] No autonomous execution bypasses approval gate
- [x] Engineering Decision Queue deep-links to Execution workspace (Wave 2)
- [ ] Day-One: first fix suggested by minute 45; user can approve from UI *(journey gate → P-09)*
- [ ] Audit event emitted for approve/reject in UI viewer *(backend ready → P-08)*
- [ ] `/findings/:id` (M019) full page *(drawer + bridge ✅ → P-05)*

## Testing

- `tests/unit/product/` execution + fix agent suites
- `tests/unit/autonomous/`
- Integration: finding → suggest fix → approve → verify store update
- Security: permission denied for viewer role

## Estimated duration

**2–3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Autonomous trust | Strict approve gate; audit everything |
| AI failure modes | Graceful degradation; show "reasoning unavailable" |

## Exit criteria

✓ Execution loop closed in UI  
✓ **Customer value:** Team moves from insight to action inside Venruk

---

# Sprint P-05 — Knowledge Workspace

## Sprint goal

Complete the **Knowledge + Organization workspace surfaces** — blueprints, reports, passport, org drill-downs, face modes, onboarding, copilot chat, and **customer architecture graphs** per **`MOCK_REGISTRY.json`** (18 mocks). Closes **G-25** (Diagram Generator + M004 graph lenses).

## Purpose

FE-05 + FE-08 scope + PC-07 (Knowledge Publishing) + Organization workspace (FE-06). Closes **Execute → Document** loop, org portfolio visibility, and **Understand → Visualize** (real dependency/architecture/flow diagrams — not hotspot list placeholders).

## Repository modules

| Module | Path |
|--------|------|
| Knowledge product | `src/venruk/product/knowledge/` |
| Learning product | `src/venruk/product/learning/` (cross-links) |
| Reports | `src/venruk/reports/generator.py`, `html.py`, `sarif.py` |
| Projections | `src/venruk/projections/engineering_projection.py` |
| DNA / topology | `src/venruk/intelligence/` |
| Import graph | `src/venruk/scanners/architecture/import_graph.py` |
| Knowledge graph | `src/venruk/intelligence/graph.py`, `knowledge_graph_query.py` |
| Reachability / attack paths | `src/venruk/intelligence/reachability_analyzer.py` |
| Graph CLI | `src/venruk/cli/commands/graph.py` |
| Diagram standards | `docs/architecture/06-Venruk_VPAS/DIAGRAM_STANDARDS.md` |
| M004 widgets | `DependencyGraphWidget`, `ArchitectureHealthWidget` — `dashboard/web` batch-bc |
| BFF knowledge routes | dashboard knowledge route module |
| Export engine | `src/venruk/reports/` |
| Org workspace routes | `dashboard/web` organization sub-router |
| Face modes | `workspace-modes.ts`, engineering face mode shells |
| Segment hook | `useCustomerSegment()` — solo vs org nav visibility |

## Current status

| Area | Status |
|------|--------|
| Blueprint generation | Backend exists; gallery UI missing |
| Repository passport | Partial |
| DNA widgets | Partial |
| Knowledge publishing | PC-07 `partial` |
| Report HTML/PDF | `partial` per ENG-0414 |
| Organization sub-routes | **Not implemented** (M010–M015) |
| Face modes (Trends, Benchmarks, Repo, Executive) | **Design only** (M004–M006, M018, M029) |
| Onboarding wizard | **Design only** (M023) |
| Notifications center | BFF exists; dedicated UI missing (M025) |
| Copilot chat panel | **Design only** (M035) |
| PR review surface | Partial (M026) |
| Command palette overlay spec | Partial (M024) |
| **M004 interactive architecture graph** | **Mock only** — `DependencyGraphWidget` is PanelList placeholder; `_dependency_graph_dto` uses hotspot files, not real edges |
| **`derive_topology_view`** | **Weak** — finding hotspots only; `ImportGraph` not wired to EKPP or dashboard |
| **`venruk graph`** | JSON + Mermaid only; no `--kind`; no PNG/SVG |
| **EKPP flow blueprints** | Strategy doc lists data/event/control flow — **not implemented** (only architecture/security/dependency templates exist) |
| **Mermaid → image render** | **Missing** — publish pipeline outputs md/html/pdf text; no PNG/SVG render step |

## Dependencies

**P-02**, **P-03** (scan + engineering context)

## Deliverables

1. Knowledge workspace: Blueprints, Reports, Passport, DNA, Tech Debt pages
2. Blueprint gallery with generate / view / export / share
3. Architecture Review + Security Review report viewers (Day-One minutes 18–25)
4. Repository Passport card (shareable summary)
5. Technical debt dashboard widget wired to `docs/engineering/TECH_DEBT_DASHBOARD` API or equivalent BFF
6. Knowledge publish flow: draft → review → published artifact in store
7. Repository home (FE-08): timeline, history, blueprint tab
8. Export: PDF/HTML/MD from UI
9. PC-07 sync subscriber visible in UI (publish status)
10. **Organization workspace (G-16):** `/organization` portfolio; `/organization/projects`, `/people`, `/reports`; `/organization/projects/:slug` overview (M010–M015)
11. **Engineering face modes (G-18):** Repository/Architecture (M004), Executive summary (M005), Executive Paper (M006), Trends (M018), Benchmarks (M029)
12. **Onboarding wizard (G-22):** `/onboarding` Day-One flow (M023) — connect repo → first scan → first value
13. **Notifications center:** `/notifications` page wired to `/api/workspace/notifications` (M025)
14. **PR review surface:** `/engineering/reviews` with copilot citations (M026)
15. **Copilot chat panel:** `/copilot` general assistant (M035)
16. **Knowledge drill-downs:** `/knowledge/blueprints/:id` viewer (M027); `/knowledge/passport` shareable view (M028)
17. **Command palette overlay** per M024 spec (extends P-02 shell)
18. **`useCustomerSegment()`:** sidebar items, empty states, tier gates per registry `segment_visibility`

### Diagram Generator + Graph Lens Wiring (G-25)

**Closes G-25.** One engine, two surfaces: **live dashboard (M004)** + **CLI/publish (EKPP PC-07)**. Reuses existing scanners — no new PC-* capability ID; extends PC-07 and M004.

**Architecture rule:** Visualization consumes engineering knowledge; it does not invent facts (VPAS `06_ENGINEERING_VISUALIZATION.md`, EKPP K1 guardrails).

| ID | Deliverable | Modules / paths | Closes gap |
|----|-------------|-----------------|------------|
| **DG-01** | **`DiagramGenerator` service** — canonical `DiagramSpec` (kind, nodes, edges, mermaid, metadata, snapshot_id) | New thin module under `product/knowledge/` or `intelligence/diagrams/`; consumed by BFF + CLI + BlueprintEngine | Single source for all customer diagrams |
| **DG-02** | **Diagram kinds (phase 1)** — `architecture`, `dependency`, `security` wired to real scan data | `ImportGraph`, `KnowledgeGraph`, `reachability_analyzer` | Replaces hotspot-only `derive_topology_view` for component objects |
| **DG-03** | **Diagram kinds (phase 2)** — `data_flow`, `event_flow`, `control_flow` (scoped: repo-wide data/API; inferred events; entrypoint sequence slice) | Route/OpenAPI inference, job/webhook catalog, call-graph slice | EKPP strategy blueprints not yet built |
| **DG-04** | **M004 graph lens UI** — Repository face mode (`/engineering?mode=repository`) with lens tabs: Structure · Dependencies · Security paths · Data flow · Events · Control | `ArchitectureHealthWidget` hero canvas, `DependencyGraphWidget` → interactive graph (not PanelList); motion: `graph_node_focus`, `graph_layer_expand` | M004 mock fidelity |
| **DG-05** | **BFF graph payload** — `/v1/api/workspace/view/repository` returns `DiagramSpec` per lens + node drill-down (findings, ownership) | `projections/batch_b.py`, workspace routes | Registry `data_sources` for M004 |
| **DG-06** | **Wire `ImportGraph` → Knowledge Objects** — `component` object uses module nodes/edges + cycle/coupling metrics, not file hotspots only | `knowledge_objects.py`, `dna_topology.py` | EKPP blueprint diagram quality |
| **DG-07** | **CLI: `venruk graph --kind`** — `architecture \| dependency \| security \| dataflow \| events \| control`; `-f json \| mermaid \| png \| svg` | `cli/commands/graph.py` | Customer CI/docs export |
| **DG-08** | **Mermaid render pipeline** — `DiagramSpec` → PNG/SVG/PDF embed via headless render (mermaid-cli or Playwright); attach to publish manifest | `product/knowledge/export.py`, `publishing.py`, ENG-0406 | Image export gap |
| **DG-09** | **EKPP blueprint templates** — add `data_flow`, `event_flow` kinds; `control_flow` as report section or blueprint subsection | `templates/__init__.py`, `blueprint_engine.py` | Strategy doc § Blueprint Engine |
| **DG-10** | **Blueprint viewer embed** — M027 `/knowledge/blueprints/:id` renders embedded diagrams (Mermaid + optional PNG) | Knowledge drill-down UI | Publish + view loop |
| **DG-11** | **Export from graph UI** — “Export lens” → `.mmd` / `.png` / add to blueprint | M004 toolbar action → BFF export | Day-One delight |

**Explicitly deferred from G-25 (post-GA or P-09 polish unless pulled forward):**

| Item | Reason |
|------|--------|
| EKPP blueprints: infrastructure, deployment, migration, scalability, modernization | Listed in strategy; no K2 template — schedule post-GA |
| Publishing targets: Confluence, Notion, SharePoint, GitBook, GitHub Wiki | External integrations — post-GA |
| Graphify as customer feature | Dev/agent tool only — not product UI |
| Separate mock M040 full-screen Graph Explorer | Optional; M004 lenses sufficient for GA unless UX review demands it |
| Fleet/portfolio multi-repo graph merge | PV-01 / P-08 — not P-05 scope |

**DG dependency order:**

```
ImportGraph + KnowledgeGraph (scan artifacts)
    └─► DG-01 DiagramGenerator
         ├─► DG-02/03 diagram kinds
         ├─► DG-06 Knowledge Objects (component topology)
         ├─► DG-05 BFF → DG-04 M004 lenses
         ├─► DG-07 CLI venruk graph --kind
         ├─► DG-08 mermaid → PNG/SVG
         └─► DG-09/10 EKPP blueprints + M027 viewer
```

## Acceptance criteria

- [ ] Day-One: blueprint by minute 25; passport by minute 30
- [ ] Reports render from real scan/store data
- [ ] Blueprint gallery lists ≥1 blueprint per scanned repo
- [ ] Export downloads valid HTML/PDF
- [ ] Knowledge publish creates retrievable artifact via BFF
- [ ] `tests/unit/product/test_knowledge_*` green
- [ ] No placeholder report templates in production mode
- [ ] Organization sub-routes render per mocks M010–M015 (no lorem ipsum)
- [ ] Onboarding wizard completes Day-One path without CLI (M023)
- [ ] Face mode switch updates engineering widgets without full page reload
- [ ] `/copilot` and `/notifications` reachable from shell nav
- [ ] **G-25:** M004 Repository mode shows interactive graph (not list placeholder) with ≥3 lenses switching without full reload
- [ ] **G-25:** Dependency lens shows real import edges from `ImportGraph`; ≥1 cycle or coupling metric surfaced on fixture repo
- [ ] **G-25:** Security lens shows finding-linked nodes; click node opens finding drawer
- [ ] **G-25:** `venruk graph . --kind dependency -f mermaid` writes valid `.mmd`; `--kind security -f json` matches BFF payload schema
- [ ] **G-25:** `venruk publish blueprint <id> . -t markdown,html,png` (or svg) includes rendered diagram asset in manifest
- [ ] **G-25:** `venruk blueprint dataflow` and `venruk blueprint eventflow` compose from Knowledge Objects (no invented nodes)
- [ ] **G-25:** Blueprint viewer (M027) displays embedded Mermaid + exported PNG for architecture blueprint
- [ ] **G-25:** `tests/unit/product/knowledge/` + new diagram generator tests green; no regression on K1–K7 gates

## Testing

- Product knowledge test suite
- `tests/unit/reports/`
- **`tests/unit/intelligence/` or `tests/unit/product/knowledge/test_diagram_generator*.py`** — DiagramSpec golden files per kind; ImportGraph fixture cycles
- **`tests/integration/devex/test_repository_graph_lenses*.py`** — BFF `/v1/api/workspace/view/repository` returns edges for dependency lens
- E2E: M004 lens switch + node focus + export `.mmd` (Playwright)
- E2E Day-One journey minutes 18–35
- Snapshot test for passport JSON schema

## Estimated duration

**3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Report fidelity | Gate on real fixture repos |
| PDF pipeline | Fallback to HTML export if PDF flaky |
| Diagram scope creep | Phase 1 (DG-02) gates M004 GA; phase 2 flow lenses (DG-03) may slip to P-05 tail or P-06 without blocking org/knowledge routes |
| Mermaid render flakiness | Cache rendered PNG per snapshot_id; fallback to Mermaid source in UI |

## Exit criteria

✓ Knowledge workspace completes the **document** pillar  
✓ **Diagram Generator (G-25)** closes M004 graph placeholder — customers see real architecture, dependency, and security topology  
✓ **Customer value:** Team shares engineering intelligence **and visual architecture** with stakeholders

---

# Sprint P-06 — Backend Production Hardening

## Sprint goal

Harden the **platform runtime** for multi-tenant production — APIs, persistence, workers, policy, billing seam, and CI truth completion.

## Purpose

`02_BACKEND_PROGRAM.md` completion. Close G-03, G-05, G-06, G-07, G-09. **No new capabilities** — depth only.

## Repository modules

| Module | Path |
|--------|------|
| API server | `src/venruk/api/server.py` |
| Dashboard BFF | `src/venruk/dashboard/server.py`, `v1_routes.py` |
| Store | `src/venruk/store/`, `_postgres.py`, `_postgres_indexes.py` |
| Billing | `src/venruk/platform/billing.py` |
| Governance | `src/venruk/governance/ci_policy.py` |
| Engineering OS | `src/venruk/engineering_os/` |
| Workers | `src/venruk/cli/commands/worker.py`, fleet scheduler |
| Job orchestrator | `src/venruk/app/job_orchestrator.py` |
| Query engine | `src/venruk/intelligence/query/engine.py` |
| HTTP middleware | `src/venruk/platform/http_middleware.py` |
| SLO | `src/venruk/platform/slo.py` |
| OpenAPI | `docs/api/openapi_v1.json` |

## Current status

| Area | Status |
|------|--------|
| REST APIs | Implemented — inconsistent error contracts |
| Postgres indexes | **Stub** (`NotImplementedError`) |
| Billing | JSONL adapter; Stripe deferred |
| Domain policy | Not domain-scoped (G-03) |
| Query engine | Stub methods |
| Workers/queue | Tested; production backpressure TBD |
| API latency | Targets documented; not all met |

## Dependencies

**P-00** (CI baseline); parallel with P-01…P-05

## Deliverables

1. **Postgres indexes implemented** — findings, scans, workspace, deployment (`_postgres_indexes.py`)
2. **Domain-scoped policy** — org/portfolio/repo rules in `governance/ci_policy.py` + API evaluate endpoint
3. **Billing production path** — Stripe sync when `STRIPE_SECRET_KEY` set; entitlement middleware on metered jobs
4. **API standards** — RFC 9457 errors, correlation ID, pagination, consistent DTOs across BFF
5. **OpenAPI updated** — all `/v1/api` routes documented
6. **Background jobs** — retry, DLQ visibility, queue metrics
7. **Query engine** — implement existing stub methods used by tests/consumers (no new query types)
8. **Rate limiting** — per-tenant limits enforced at gateway middleware
9. **Engineering session** — every BFF request carries org/repo/session context
10. **Full CI green** — complete P-00 nightly suite; zero P0 test failures
11. **ADR-025 respect** — pgvector/full memory deferred; session continuity hardened only
12. **Governance BFF + UI (G-19):** `/v1/api/governance/suppressions` CRUD; `/settings/policies` editor (M022); `/settings/suppressions` manager (M036)
13. **Platform ops face mode (M012):** engineering widgets for fleet health, job queue, worker status

> **INTEL Bucket 2 (approved 2026-07-21):** B2-1, B2-2, B2-8 + entitlements wiring start — [P-06/README.md](./P-06/README.md) · [INTEL_B2_SCHEMA_SPEC.md](./INTEL_B2_SCHEMA_SPEC.md)

## Acceptance criteria

- [ ] `store/_postgres_indexes.py` — zero `NotImplementedError`
- [ ] Policy evaluate accepts domain scope; tests cover org/repo isolation
- [ ] Billing events sync to Stripe in staging with test key
- [ ] Entitlement blocks over-limit fleet jobs with clear error
- [ ] API P95 < 200ms for health/metrics; dashboard BFF < 500ms on standard fixtures
- [ ] `make check-full` green
- [ ] `tests/unit/store/test_postgres_rls.py` + new index tests green
- [ ] `tests/unit/platform/test_gtm_production_readiness_mp6_3.py` green
- [ ] Suppression rules API + UI functional (M036); policy editor saves domain-scoped rules (M022)

## Testing

- Full `pytest tests/`
- `tests/unit/platform/test_soc2_progress_mrp14.py`
- `tests/unit/platform/test_phase6_*` regression
- Load test: tenant isolation under concurrent requests
- Billing integration test with Stripe test mode

## Estimated duration

**3 weeks** (parallel track)

## Risks

| Risk | Mitigation |
|------|------------|
| Postgres migration | Forward-only migrations; backup before deploy |
| Stripe scope | Adapter-only until keys provisioned |
| Query engine scope creep | Implement only existing interface |

## Exit criteria

✓ Backend is **multi-tenant production-grade**  
✓ **Customer value:** SaaS backend survives real org load without data leaks

---

# Sprint P-07 — Cloud Platform

## Sprint goal

Make Venruk **deployable, observable, and recoverable** on Kubernetes with production operations.

## Purpose

`03_CLOUD_PROGRAM.md` completion. One-click Helm deploy with monitoring, backups, secrets, and CI/CD release path.

## Repository modules

| Module | Path |
|--------|------|
| Helm | `deploy/helm/venruk/` |
| Docker | `Dockerfile`, `docker-compose.yml` |
| Workflows | `.github/workflows/production-release.yml`, `venruk-check.yml` |
| SLO monitor | `src/venruk/platform/slo_monitor.py` |
| Health | `src/venruk/platform/health.py` |
| Residency | `src/venruk/store/residency.py` |
| SaaS control plane | `src/venruk/saas/control_plane.py` |
| Operations docs | `docs/operations/`, `docs/enterprise/SAAS_DEPLOYMENT_GUIDE.md` |

## Current status

| Area | Status |
|------|--------|
| Helm chart | Implemented |
| CI/CD | Progressive gate; manual production release |
| Observability | `/metrics`; OTel optional — no default dashboards |
| Backups/DR | Gate tests pass; prod proof partial |
| Secrets | Env-based; Vault integration documented not wired |
| Trivy/Bandit CI | Non-blocking |
| Air-gap | Documented; bundle not shipped |

## Dependencies

**P-06** (application hardening for prod deploy)

## Deliverables

1. Helm values for dev / staging / production profiles
2. CI/CD: staging auto-deploy; production manual with `check-full` gate
3. Observability pack: Prometheus scrape, Grafana dashboard JSON, alert rules
4. OTel tracing optional but documented default for SaaS
5. Backup CronJob verified + restore drill runbook (`docs/operations/`)
6. Secrets: K8s secrets + rotation procedure; Vault stub documented
7. **Blocking security CI** — Critical/High Trivy/Bandit fail build
8. SBOM generation in release pipeline
9. Image signing + scan gate
10. Air-gapped release bundle script + verification
11. Multi-AZ deployment guide; RTO/RPO attestation template

> **INTEL Bucket 2 (approved):** B2-7 TelemetryIngestPort stub — [P-07/README.md](./P-07/README.md) · [INTEL_B2_SCHEMA_SPEC.md](./INTEL_B2_SCHEMA_SPEC.md)

## Acceptance criteria

- [ ] `helm install` → all pods ready < 10 min on clean cluster
- [ ] `/health/ready` passes after deploy; smoke tests automated
- [ ] Grafana dashboard shows API latency, queue depth, error rate
- [ ] Backup + restore drill completed once in staging
- [ ] Production release workflow requires `check-full` green
- [ ] Trivy Critical/High blocks merge
- [ ] `tests/unit/platform/test_backup_restore_mrp09.py` + DR tests green
- [ ] Deployment runbook reviewed by on-call owner

## Testing

- Helm lint + `helm template` snapshot
- Smoke: deploy → scan job → dashboard health
- Chaos: kill worker pod → job recovers
- Restore drill from backup

## Estimated duration

**2–3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Cloud cost | Autoscaling bounds in Helm values |
| Observability gap | Minimum viable dashboards Day 1 |

## Exit criteria

✓ Platform runs **unattended** in staging  
✓ **Customer value:** Ops team deploys Venruk with Helm and sees health on Grafana

---

# Sprint P-08 — Enterprise Operations

## Sprint goal

Deliver **enterprise buyer readiness** — admin, RBAC, audit, integrations, licensing, and OIDC production hardening.

## Purpose

`04_ENTERPRISE_PROGRAM.md` completion. Close G-04, G-05, G-06, **G-23** (PR Velocity). OIDC-only GA; SAML explicitly post-GA.

**Parallel track:** [PR Velocity PR-01…PR-05](#pr-velocity-track-pr-01--pr-05) — GitHub App GA is the GTM wedge; do not defer behind dashboard-only work.

## Repository modules

| Module | Path |
|--------|------|
| Trust / identity | `src/venruk/trust/identity.py`, `scopes.py`, `audit.py`, `jwt_auth.py` |
| SSO | `src/venruk/saas/oidc.py`, `jwks_provider.py`, `sso_routes.py` |
| Enterprise | `src/venruk/enterprise/coordinator.py`, `licensing.py` |
| Fleet | `src/venruk/fleet/` |
| Dashboard enterprise | `src/venruk/dashboard/enterprise.py`, `enterprise_routes.py` |
| GitHub App | `src/venruk/integrations/github_app/` |
| Compliance | `src/venruk/compliance/` |
| Webhooks | `src/venruk/integrations/webhooks.py` |
| Marketplace | `src/venruk/ecosystem/marketplace.py` |

## Current status

| Area | Status |
|------|--------|
| OIDC SSO | Pilot signed off; production hardening needed |
| SAML | Not implemented — defer post-GA |
| RBAC | API boundary implemented; admin UI thin |
| Audit | JSONL filesystem — not SIEM-native |
| GitHub App | Handler exists; not marketplace product |
| Fleet admin | CLI-strong; UI partial |
| Licensing | Partial |
| SOC 2 | Observation — calendar item |
| Settings sub-routes | **Design only** — integrations, billing, RBAC, audit, SSO, webhooks, API keys (M021, M030–M034, M037) |
| Compliance face mode | **Design only** (M017) |
| BFF partial | `/v1/api/enterprise/licensing`, `/v1/api/trust/audit` per registry |

## Dependencies

**P-06**, **P-07**, **P-02** (admin UI in settings/org workspace)

## Deliverables

1. **OIDC production profile** — RS256 only, JWKS rotation on `kid` miss, no dev JWT in prod
2. Organization admin UI: users, teams, roles, invites
3. RBAC management UI wired to `trust/scopes.py`
4. Audit log viewer with export (CSV/JSON) for compliance pack
5. Domain policy admin UI (ties to P-06 policy engine)
6. Fleet management UI: register repos, schedule scans, health dashboard
7. **GitHub App GA (PR-01)** — install flow, Checks in PR, webhook hardening; enables PR-03…PR-05
8. Licensing + usage dashboard; tier limits visible to org admin
9. Billing admin view (usage, invoices link to Stripe portal)
10. SIEM-friendly audit export adapter (webhook or file shipper)
11. Settings workspace (FE-07) — **dedicated sub-routes per mock registry (G-20):**
    - `/settings/integrations` hub (M021)
    - `/settings/billing` + `/v1/api/enterprise/licensing` (M030)
    - `/settings/roles` RBAC editor (M031)
    - `/settings/audit` + `/v1/api/trust/audit` export (M032)
    - `/settings/security` SSO/OIDC admin (M033)
    - `/settings/webhooks` alerting (M034)
    - `/settings/api-keys` portal (M037)
12. **Compliance face mode (M017):** engineering workspace compliance widgets wired to audit/policy BFF
13. Data residency controls exposed for EU/US (`store/residency.py`)
14. Trust center content aligned with real cert status (no over-claim)
15. Marketplace backend stub only — UI deferred post-GA (M038)

> **INTEL Bucket 2 (approved):** B2-3, B2-4, B2-5, B2-6, B2-9 — subordinate to PR-01; drop B2-5 → B2-4 if slip — [P-08/README.md](./P-08/README.md) · [INTEL_B2_SCHEMA_SPEC.md](./INTEL_B2_SCHEMA_SPEC.md)

## Acceptance criteria

- [ ] SSO security checklist 8/8 pass in production profile
- [ ] Org admin can invite user, assign role, revoke access
- [ ] Audit record for every admin action
- [ ] GitHub App installs on test org; Check appears on PR
- [ ] Fleet UI registers repo and schedules scan
- [ ] Entitlement limits enforced per tier
- [ ] `tests/unit/trust/test_sso_security_review_mrp14.py` green
- [ ] `tests/performance/test_fleet_2000_p6_5.py` regression green
- [ ] SAML documented as post-GA; OIDC-only GA stance in trust center
- [ ] All settings sub-routes (M021, M030–M034, M037) render with real BFF data
- [ ] Compliance face mode (M017) shows audit/policy posture for org admin

## Testing

- SSO E2E with staging IdP
- RBAC matrix tests per role
- GitHub App integration tests
- Fleet UI E2E
- Pen-test regression on auth paths

## Estimated duration

**3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| GitHub marketplace delay | Ship private App first; public listing parallel |
| SAML enterprise demand | Document OIDC compatibility matrix for Okta/Azure AD |
| SOC 2 calendar | Engineering delivers evidence; GRC owns cert date |

## Exit criteria

✓ Enterprise buyer can **evaluate, govern, and integrate**  
✓ **Customer value:** Security team signs off on OIDC pilot → production

---

# Sprint P-09 — Launch Readiness

## Sprint goal

Prepare **public launch** — documentation, onboarding, polish, legal, support, and Day-One journey verification.

## Purpose

`05_LAUNCH_PROGRAM.md`, `06_GA_CHECKLIST.md`, `07_DAY_ONE_CUSTOMER_JOURNEY.md`, `08_PRODUCT_POLISH_CHECKLIST.md`, `10_RELEASE_PLAYBOOK.md`.

**Gate:** PR Velocity exit (G-23) and Platform Velocity **PV-04** executive-artifact demo must pass before P-09 sign-off.

## Repository modules

| Module | Path |
|--------|------|
| Product guide | `docs/VENRUK_COMPLETE_PRODUCT_GUIDE.md` |
| CLI | `src/venruk/cli/app.py` |
| Install | `install.sh`, `docs/engineering/PACKAGING.md` |
| Demo fixtures | `docs/platform_qualification/fixtures/` |
| Delight | `src/venruk/product/delight/` |
| README | `README.md` |
| Trust / enterprise docs | `docs/enterprise/TRUST_CENTER.md`, legal templates |
| Release | `.github/workflows/production-release.yml` |

## Current status

| Area | Status |
|------|--------|
| Product guide | Complete (2026-07-11) |
| README | Placeholder dashboard image |
| Landing/pricing | Not in repo |
| Day-One journey | Documented; not E2E verified |
| Polish checklist | Open items |
| Legal | Templates exist; need publication |
| Support channels | Documented |
| VDS themes | Editor Gray + Executive Hybrid **missing** (G-21) |
| Mock fidelity | 37/39 surfaces design-only; visual regression not started |
| Responsive spec | M039 not implemented |

## Dependencies

**P-03…P-08** (all customer paths must work)

## Deliverables

1. **Day-One E2E verified** — automated + manual run of 60-minute journey
2. README + quick start updated for GA (accurate screenshots, PyPI install)
3. Documentation pass: install, CLI, dashboard, API, blueprints, FAQ
4. Demo repository + sample reports + blueprint gallery content
5. CLI polish: progress indicators, helpful errors, consistent Rich output
6. Product polish checklist 100% for P0 UI/CLI/API items
7. Legal: privacy, terms, cookie policy published
8. Trust center + status page live (accurate cert state)
9. Support: help center structure, GitHub Discussions, email routing
10. Onboarding flow: signup → workspace → connect repo → first value
11. Telemetry/crash reporting wired (privacy-compliant)
12. Release candidate process per `10_RELEASE_PLAYBOOK.md`
13. Fill `01_FRONTEND_PROGRAM.md` gap content from executed work (retro doc only)
14. **Mock fidelity pack (G-21, G-22 polish):**
    - Ship **Editor Gray** theme (`editor-gray.css`) + **Executive Hybrid** sidebar override (M007)
    - Playwright **visual regression** baselines for all 39 `mock_asset` PNGs (`implementation_gaps.p09_required_for_fidelity`)
    - Onboarding wizard motion polish (extends P-05 M023 route)
15. **Responsive implementation (M039):** tablet/mobile breakpoints per registry layout spec
16. Update README screenshots from regression baselines (not placeholder art)

## Acceptance criteria

- [ ] Day-One journey completes in < 15 min time-to-first-value (median of 3 runs)
- [ ] `06_GA_CHECKLIST.md` — all **Product**, **Security**, **Infrastructure** P0 items checked
- [ ] Stranger can install from PyPI without founder help
- [ ] Documentation links resolve; no archive symlink confusion for users
- [ ] CLI startup < 1s; `venruk version` works post-install
- [ ] Product polish: "feels premium" sign-off from UX owner
- [ ] RC deployed to staging; smoke tests pass
- [ ] No P0 open bugs
- [ ] All four themes switchable globally; code panes stay dark per vision doc
- [ ] Visual regression CI passes against MOCK_REGISTRY mock assets (≥95% pixel match threshold)
- [ ] M039 responsive spec verified at 768px and 1280px breakpoints

## Testing

- Full Day-One scripted E2E
- Playwright visual regression suite vs `FRONTEND/mocks/*.png`
- `tests/integration/test_cli.py` full suite (not smoke-only)
- Documentation link checker
- RC smoke per release playbook
- 3 design-partner dry-run onboarding sessions

## Estimated duration

**2–3 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| GTM ahead of product | Hard gate: Day-One must pass |
| Over-polish | Time-box; P0 polish only per checklist |

## Exit criteria

✓ Launch materials match **actual product**  
✓ **Customer value:** Stranger succeeds without founder call

---

# Sprint P-10 — General Availability

## Sprint goal

Execute **General Availability** — production release, pilot graduation, monitoring active, zero P0 debt.

## Purpose

Final gate. `06_GA_CHECKLIST.md` complete. `10_RELEASE_PLAYBOOK.md` executed. Program closure.

## Repository modules

All modules — verification only. **No new code except hotfixes.**

## Current status

Pre-GA — all prior sprints must be exit-green.

## Dependencies

**P-00 … P-09** all exit criteria met

## Deliverables

1. GA release tag (`1.0.0` or agreed semver) with changelog
2. PyPI **Production** classifier (exit Alpha/Beta)
3. Production deployment to SaaS environment
4. `production-release.yml` executed with evidence artifact
5. Air-gapped bundle published alongside SaaS release
6. GA announcement materials (blog, changelog, status page)
7. Design partner → paying customer conversion (≥1)
8. SOC 2 observation evidence pack current (cert date per GRC calendar)
9. Post-GA monitoring: 72-hour hypercare rotation
10. **`99_MASTER_PRODUCTION_SPRINT_PLAN.md` status → COMPLETE**
11. Debt register: **zero P0 items**; P1 items triaged to post-GA backlog
12. Update `BUILD_STATUS_GAP_MATRIX.md` — all engineering gaps closed or explicitly deferred post-GA

## Acceptance criteria

All items from `06_GA_CHECKLIST.md` and `00_GA_MASTER_EXECUTION_PLAN.md` GA definition:

- [ ] Engineering Experience complete
- [ ] Backend complete
- [ ] Cloud complete
- [ ] Enterprise complete (OIDC path)
- [ ] Documentation complete
- [ ] Website / landing live
- [ ] Support active
- [ ] Billing live
- [ ] Authentication complete
- [ ] Production deployment verified
- [ ] Pilot customers successfully onboarded
- [ ] Production monitoring active
- [ ] **No P0 blockers remain**
- [ ] Crash-free sessions > 99.9% (72h post-launch)
- [ ] Dashboard load < 2s P95
- [ ] CLI startup < 1s

## Testing

- Full `make check-full`
- Production smoke suite
- Rollback drill
- On-call runbook walkthrough
- GA checklist sign-off meeting

## Estimated duration

**1–2 weeks**

## Risks

| Risk | Mitigation |
|------|------------|
| Last-minute P0 | RC freeze 1 week before GA |
| Launch incident | Hypercare + rollback playbook ready |

## Exit criteria

✓ **General Availability declared**  
✓ **Customer value:** Public customers adopt without hand-holding  
✓ This document superseded by post-GA maintenance roadmap only

---

# Cross-cutting requirements (every sprint)

## Engineering rules

| Rule | Enforcement |
|------|-------------|
| VPAS frozen | No edits under `docs/architecture/06-Venruk_VPAS/` |
| No new PC-* / ENG-* capabilities | Registry status updates only |
| Reuse modules | Prefer extend over create |
| Gateway-only frontend | No direct VPAS imports in `dashboard/web` |
| Approve-gated autonomy | No silent auto-execution |
| ADR-025 deferrals honored | pgvector, Gen6–8, Gen10 out of scope |
| **Mock registry authority** | Dashboard routes/components match `MOCK_REGISTRY.json`; no orphan UI |

## Testing ladder

| Level | When |
|-------|------|
| Unit | Every PR |
| Gate paths | Every PR (`make check`) |
| Full suite | Nightly from P-00; blocks release from P-06 |
| E2E Day-One | P-09, P-10 |
| **PR Velocity E2E** | PR-01 gate; PR-05 before P-10 |
| **Platform Velocity demo** | PV-04 before P-09; PV-05 at P-10 |
| **DPO post-GA** | After P-10 only; no DPO work in GA gate paths |
| **Visual regression vs mocks** | P-09 gate; expand per sprint from P-05; **M004 graph canvas** baseline in P-05 |
| Load/fleet | P-06, P-08 regression |

## Observability (from P-07 onward)

Every sprint ships with: structured logs, metric counters for new paths, correlation IDs on errors, dashboard panel or alert if customer-facing.

---

# Post-GA backlog (explicitly deferred)

**Do not schedule before GA exit.** Per `00_PRODUCTION_READINESS_PROGRAM.md` and ADR-025.

| Item | Reason |
|------|--------|
| **Developer Product OS (DPO-01…DPO-11)** | **Primary post-GA product track** — see § Post-GA Developer Product OS; [DEVELOPER_PRODUCT_OS.md](./DEVELOPER_PRODUCT_OS.md) |
| Gen10 (ENG-0900…0907) | Future evolution |
| SAML SSO | Post-GA enterprise expansion |
| pgvector semantic memory | ADR-025 deferral |
| IDE marketplace extensions | Separate repos |
| Slack/Teams/wallboard/mobile renderers | Gen7–8 deferral |
| FedRAMP | Market-dependent |
| F500 logo GTM | Calendar/GTM |
| Engineering Execution Platform expansion | Post-GA program |
| Knowledge/Learning expansion | Post-GA program |
| Adaptive/personalized UI (2031) | Experience plane deferral |
| EKPP publishing: Confluence, Notion, SharePoint | External integrations |
| Full-screen Graph Explorer mock M040 | Optional; M004 lenses sufficient unless UX demands |

---

# Final validation

| Check | Status |
|-------|--------|
| ✓ VPAS unchanged | Required every sprint |
| ✓ Product Strategy unchanged | Required |
| ✓ Production Readiness respected | This document implements it |
| ✓ Existing modules reused | Module tables per sprint |
| ✓ No duplicated work | Single owner per gap in closure map |
| ✓ Every sprint independently deployable | Exit criteria per sprint |
| ✓ Every sprint customer focused | Customer value line per sprint |
| ✓ Roadmap leads directly to GA | P-10 GA declaration |
| ✓ Mock registry gaps scheduled | G-16…G-22 + Face UX allocation section |
| ✓ PR + Platform Velocity scheduled | G-23 (PR-01…PR-05), G-24 (PV-01…PV-05) |
| ✓ Diagram Generator + graph lenses scheduled | G-25 (DG-01…DG-11) in P-05 |
| ✓ Developer Product OS scheduled post-GA | G-26 (DPO-01…DPO-11); not GA-blocking |

---

# Document control

| Field | Value |
|-------|-------|
| Replaces | Ad-hoc sprint plans for GA scope |
| Updated by | Lead Staff Engineer at each sprint exit |
| Live status | [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md) |
| Review cadence | Weekly founder dashboard per `00_GA_MASTER_EXECUTION_PLAN.md` |
| Next action | **P-05** Knowledge Workspace — start when approved; use [MOCK_REGISTRY_MAP.md](./FRONTEND/MOCK_REGISTRY_MAP.md) for M001–M039 surface priority |

---

**From this point until General Availability, this is the only execution roadmap.**

*Great software is built through architecture. Great products are built through execution. This document is the execution.*

---

END
