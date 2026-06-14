# Face of Venruk — Architecture Freeze v3 ARB Report

| Field | Value |
|-------|-------|
| **Also known as** | Engineering Workspace ARB, Face freeze sign-off, Intelligence Console freeze |
| **Index** | [FACE_OF_VENRUK_INDEX.md](./FACE_OF_VENRUK_INDEX.md) |
| **Supersedes** | Informal chat review only — complements [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](./ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) |
| **Status** | **Approve Architecture Freeze (conditional)** |
| **Date** | 2026-06-28 |
| **Reviewer stance** | Architecture Review Board — production platform, 5–10 year horizon |
| **Scope** | Final approval before Face implementation — **not** a redesign |
| **Wave B** | **Not started** — P0 artifacts block implementation, not planning |

---

## Context

Venruk has completed Platform Core, Generations 1–4, Platform Integration, Phase 5 foundation, Wave A (MRP-01–04), PQP reviews, and multiple architecture reviews.

This document is the **final ARB approval** for the **Engineering Workspace ("The Face of Venruk")** under **Architecture Freeze v3**.

It does **not** redesign the platform. It identifies only weaknesses that would force redesign within 5–10 years, or defers work correctly to Gen5–Gen9.

**Ground truth (code at review time):**

- `WorkspaceService` (ADR-012) is the production seam.
- `EngineeringWorkspace`, `DashboardKind`, and projection stubs exist.
- `dashboards: tuple[DashboardModel]` still lives inside the domain model — **contradicts v3** (P0 fix).
- `src/venruk/reports/` still renders from `ScanResult` — migration pending.
- `IntelligenceSnapshot` and `ScanReport` are **named in v3** but **not yet implemented in code**.

---

## Long-term platform evolution (frozen vision summary)

```
Platform Core → Gen1 (Native Scanner) → Gen2 (Graph/Reachability)
  → Gen3 (Learning) → Gen4 (Governance/Copilot)
  → Phase 5 (Engineering Workspace / Face / Reporting / Workflow)
  → Phase 6 (Decision Records, Capability IDs, Marketplace foundation)
  → Gen5 (Repository Intelligence) → Gen6 (AI Engineering Engine)
  → Gen7 (Enterprise Intelligence) → Gen8 (Agent Platform) → Gen9 (Engineering OS)
```

**Principle:** AI augments summaries, recommendations, explanations, prioritization, coaching — **never owns engineering truth**. Findings, governance, lifecycle, scores, and correlations remain deterministic.

---

## Target architecture under review (v3 planes)

| Plane | Components |
|-------|------------|
| **Compute** | Repository → Scanner → Correlation → Governance → Review (frozen) |
| **Persistence** | IntelligenceSnapshot, Finding Lifecycle, Scan Event Log, Trend Store |
| **Domain** | EngineeringWorkspace, Workspace Builder, Diff Engine |
| **Intelligence Services** | Brief, Decision Queue, Recommendations, Sprint Planner, Risk Delta, Momentum, Auto-fix Prioritizer, Executive Summary |
| **Projection** | Projection Builder, View DTOs, Cache |
| **DX** | CLI, PR Reviews, VS Code, REST, MCP, Web Console |
| **Contract** | Versioned ScanReport Schema |
| **Export** | SARIF, JSON, Markdown, PDF |

---

## 1. Final architecture diagram

```mermaid
flowchart TB
    subgraph compute["Compute Plane (Frozen)"]
        Repo[Repository]
        Scan[Scanner Engine]
        Corr[Correlation]
        Gov[Governance]
        Rev[Review Engine]
        Repo --> Scan --> Corr --> Gov --> Rev
    end

    subgraph persist["Persistence Plane"]
        IS[IntelligenceSnapshot<br/>immutable versioned]
        FL[Finding Lifecycle Store]
        EL[Scan Event Log]
        TS[Trend Store]
        Rev --> IS
        IS --> FL
        IS --> EL
        IS --> TS
    end

    subgraph domain["Domain Intelligence (Read Models)"]
        WS[EngineeringWorkspace]
        WB[Workspace Builder]
        DE[Diff Engine]
        IS --> WB --> WS
        IS --> DE
    end

    subgraph intel["Engineering Intelligence Services"]
        EB[Engineering Brief]
        DQ[Decision Queue]
        RE[Recommendation Engine]
        RD[Risk Delta]
        EM[Engineering Momentum]
        ES[Executive Summary]
        IS --> EB & DQ & RE & RD & EM & ES
    end

    subgraph project["Projection Plane"]
        PB[Projection Builder]
        VD[View DTOs + Widget Catalog]
        PC[Read Model Cache]
        WS --> PB
        EB & DQ --> PB
        PB --> VD --> PC
    end

    subgraph contract["Contract Plane"]
        SR[ScanReport Schema vN]
        IS --> SR
    end

    subgraph dx["Developer Experience Layer"]
        CLI[CLI / TUI]
        PR[PR Reviews]
        IDE[VS Code / MCP]
        REST[REST / BFF]
        WEB[Web Console]
        PC --> CLI & PR & IDE & REST & WEB
        SR --> REST & PR
    end

    subgraph export["Export Surfaces"]
        SARIF[SARIF]
        JSON[JSON]
        MD[Markdown]
        PDF[PDF]
        SR --> SARIF & JSON & MD & PDF
    end

    subgraph future["Deferred Gen5–Gen9"]
        G5[Semantic Search / Repo Memory]
        G6[AI Engineering Engine]
        G7[Org / Fleet Intelligence]
        G8[Agent Platform]
        G9[Engineering OS]
    end

    project -.->|feeds| future
    persist -.->|feeds| future
```

---

## 2. Final layer responsibilities

| Plane | Owns | Must NOT own |
|-------|------|----------------|
| **Compute** | Scan, correlate, govern, review | UI, projections, export formatting |
| **Persistence** | Immutable snapshots, events, trends, lifecycle | Rendering; AI summaries as truth |
| **Domain** | Workspace read model, diff vs prior snapshot | Scan execution; widget layout |
| **Intelligence Services** | Brief, queue, recommendations, deltas (deterministic) | LLM-generated facts; re-scanning |
| **Projection** | View DTOs, density, persona layouts, cache | New analysis; direct scanner access |
| **Contract** | Versioned ScanReport schema, compatibility | Internal workspace shape |
| **DX** | Transport, auth, session, routing | Business logic |
| **Export** | Format adapters (SARIF, MD, PDF) | Intelligence computation |

---

## 3. Final package structure (target)

```
src/venruk/
├── app/                    # WorkspaceService, orchestrators (keep ADR-012 seam)
├── pipeline/               # Compute plane stages
├── store/                  # IntelligenceSnapshot persistence (formalize)
├── workspace/
│   ├── models.py           # EngineeringWorkspace — intelligence only, NO widgets
│   ├── builder.py          # snapshot → workspace
│   └── diff.py             # snapshot diff engine
├── intelligence/           # Engineering Intelligence Services
│   ├── brief.py
│   ├── decision_queue.py
│   ├── recommendations.py
│   ├── risk_delta.py
│   └── momentum.py
├── projections/            # Projection Plane (NEW)
│   ├── builder.py
│   ├── views/              # executive, engineering, security, compliance, pr
│   ├── widgets/            # typed widget catalog
│   └── cache.py
├── contracts/              # Contract Plane (NEW)
│   ├── scan_report/
│   │   ├── v1/schema.json
│   │   └── exporter.py     # snapshot → ScanReport
│   └── compatibility.py
├── reports/                # Export adapters only (deprecate ScanResult-as-source)
├── dashboard/              # Web BFF + Next shell (consumes projections)
├── cli/                    # TUI renderers
└── integrations/           # MCP, GitHub, IDE
```

**Migration note:** Move `build_dashboard_models()` from `workspace/builder.py` → `projections/`.

---

## 4. Final dependency rules

```
Compute → Persistence → Domain → Intelligence Services → Projection → DX/Export
                ↓
            Contract (ScanReport derived from Persistence, not Projection)

FORBIDDEN:
  DX → Scanner (direct)
  Projection → Scanner (direct)
  Renderers → ScanResult (after migration period)
  AI → Persistence write without provenance + evidence refs
  EngineeringWorkspace → widget assembly
  External clients → EngineeringWorkspace (use ScanReport or View DTO vN)
```

Dependency direction is always **inward → outward**. Gen5+ plugins attach at **Persistence** (read) and **Projection** (view), never at Compute.

---

## 5. Final event model

| Event | Producer | Consumers |
|-------|----------|-----------|
| `ScanCompleted` | Compute | Persistence writer |
| `SnapshotPersisted` | Persistence | Intelligence Services, Trend Store |
| `IntelligenceDerived` | Intel Services | Projection invalidation |
| `ProjectionBuilt` | Projection | Cache, DX |
| `DecisionRecorded` | Workflow (Phase 6) | Learning, Audit |
| `ReportExported` | Contract | Export, CI, GitHub |

**Principle:** Event-driven **invalidation**; **deterministic rebuild** from snapshot — not live recompute on every page view.

**P0 refinement:** Freeze event names and payload IDs (`snapshot_id`, `tenant_id`, `repo_id`, `scan_id`) in a one-page RFC.

---

## 6. Final data flow

```
1. Scan pipeline completes → canonical findings + metadata
2. Persist IntelligenceSnapshot (immutable, content_hash, schema_version)
3. Append Scan Event Log + update Trend Store (append-only)
4. Build EngineeringWorkspace (read model, no widgets)
5. Run Intelligence Services (deterministic derivations from snapshot + trends)
6. Build Projections (persona × density → View DTOs)
7. Export ScanReport (contract) OR render surface (TUI / Web / MCP / SARIF)
```

Surfaces never pull from Scanner; they pull from **Snapshot / Projection / ScanReport**.

---

## 7. Final API boundaries

| Boundary | Public? | Stability |
|----------|---------|-----------|
| `ScanReport` v1 JSON Schema | **Yes** — enterprise SLA | Semver; 2-version support |
| View DTO API (`/views/{kind}`) | **Yes** — web / IDE | Versioned with widget catalog |
| `EngineeringWorkspace` | **No** — internal | Can evolve |
| `IntelligenceSnapshot` | **No** — internal / store | Migration scripts |
| SARIF export | **Yes** — CI | SARIF + Venruk extensions |
| MCP tool payloads | **Yes** | Mirror ScanReport subsets |

---

## 8. Final extension points

| Extension | Hook | When |
|-----------|------|------|
| Scanner plugins | Compute | Now |
| External ingest (`--with`) | Compute | Now |
| Intelligence Service plugins | Post-snapshot derivations | Phase 5–6 |
| Projection / widget plugins | Projection Plane | Phase 6 |
| Report profile plugins | Contract | Phase 5 |
| Redaction profiles | Contract export | Phase 5 enterprise |
| Capability packs | Phase 6 | Deferred |
| AI augmentation | Gen6 | Deferred |
| Agent actions | Gen8 | Deferred |

---

## 9. Final enterprise review

**Strengths:** Frozen compute plane; AI-augmented-not-driven; contract plane; workflow integration; offline CLI/TUI dogfood.

**Refinements required (not redesign):**

- **Multi-tenancy:** `tenant_id` + `scope` on every snapshot; cache keyed by tenant.
- **Redaction profiles:** Same ScanReport root, field filters by role (developer / auditor / exec).
- **Immutable audit:** `content_hash` + optional signing on exported ScanReport.
- **Decision records (Phase 6):** `{decision_id → snapshot_id → evidence_refs[]}` — reserve hooks in Decision Queue now.

**Enterprise readiness:** 7.5/10 today → 9/10 after P0 refinements.

---

## 10. Final scalability review

Scales to **thousands of repositories** if:

- Snapshots are **tiered** (hot summary / warm report / cold archive).
- Fleet rollups are **materialized**, not N× full workspace JSON per request.
- Projection cache is **invalidated by event**, not TTL-only.

Gen7 fleet intelligence **does not require redesign** if materialization lives in Persistence/Projection, not in the React client.

**Defer:** Cross-repo graph federation, org-level semantic search → Gen7.

---

## 11. Final technical debt review

| Debt | Severity | v3 addresses? | Action |
|------|----------|---------------|--------|
| `ScanResult` → reports path | High | Partially | Deprecation timeline |
| `dashboards` inside `EngineeringWorkspace` | High | Concept yes; code no | P0: move to projections |
| No `IntelligenceSnapshot` in code | High | Named in v3 | P0: store contract |
| No `ScanReport` schema | High | Named in v3 | P0: JSON Schema v1 |
| Widget ad-hoc JSON | Medium | Partially | Widget Catalog RFC |
| Dogfood dashboard script | Low | OK for Wave A | Later: `venruk brief` → projection |

**No fundamental redesign needed** — execution debt only.

---

## 12. Review dimensions (22-point summary)

| # | Topic | Verdict |
|---|-------|---------|
| 1 | Layer boundaries | **Approve** — v3 clear; code lags on widgets |
| 2 | Dependency direction | **Approve** |
| 3 | Separation of concerns | **Approve** — enforce projection split |
| 4 | Event flow | **Approve** — document in RFC |
| 5 | Data flow | **Approve** |
| 6 | Snapshot lifecycle | **Approve** |
| 7 | Workspace responsibilities | **Approve** — narrow domain model |
| 8 | Engineering Intelligence Services | **Approve** — stay deterministic |
| 9 | Projection layer | **Approve** |
| 10 | Contract layer | **Approve** — ScanReport is law |
| 11 | Export layer | **Approve** — split interchange vs experience |
| 12 | Developer Experience layer | **Approve** |
| 13 | Future scalability | **Approve** — add materialization note |
| 14 | Enterprise readiness | **Approve with refinements** |
| 15 | Cloud readiness | **Approve** — BFF + contract, not raw workspace |
| 16 | Multi-tenancy | **Approve with refinements** |
| 17 | Plugin extensibility | **Approve** |
| 18 | Performance | **Approve** — event invalidation + cache |
| 19 | Security | **Approve** — redaction profiles |
| 20 | Maintainability | **Approve** — schema-first |
| 21 | API stability | **Approve** — ScanReport semver |
| 22 | Phase 6 + Gen5–9 compatibility | **Approve** — correct deferral |

---

## 13. Architecture score

### **8.4 / 10**

| Dimension | Score |
|-----------|-------|
| Layer boundaries | 8.5 |
| Dependency direction | 9.0 |
| Event / data flow | 7.5 |
| Workspace vs projection | 7.0 |
| Contract plane | 8.5 |
| Enterprise / multi-tenant | 7.5 |
| Gen5–9 compatibility | 9.0 |
| Implementability | 8.0 |

Prior [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](./ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) scored **7.2/10** before Persistence + Contract planes were explicit. **v3 earns +1.2** for that structural fix.

---

## 14. Go / No-Go recommendation

### **GO** — proceed to implementation after P0 refinements are written into the freeze (architecture writing, not Wave B coding).

**NO-GO** only if ScanReport schema is skipped and React/MCP become the accidental contract — that would force redesign within ~18 months.

---

## 15. Required changes (P0 — before implementation)

| # | Change | Blocks |
|---|--------|--------|
| P0-1 | Remove presentation from `EngineeringWorkspace`; widgets → `projections/` | Domain purity |
| P0-2 | Freeze Snapshot → ScanReport → Projection triangle (one-page RFC) | Drift prevention |
| P0-3 | ScanReport JSON Schema v1 + `ReportProfile` enum | REST, MCP, React |
| P0-4 | Persona entry points: `pr`, `repo`, `fleet`, `audit` | IA / landing |
| P0-5 | Deprecation timeline for `ScanResult`-as-report-source | Third canonical model |

**Optional P1 (parallel, non-blocking):**

- Widget Catalog RFC
- Fleet materialization sketch (hot / warm / cold)
- Product names: **Venruk Intelligence Console** (web), **Venruk Brief** (CLI/TUI)

---

## 16. Formal freeze statement

### **Approve Architecture Freeze**

Engineering Workspace Architecture Freeze **v3** is **approved** as the 5–10 year structural foundation for the Face of Venruk, **subject to the 5 P0 refinements above**.

**Reject Architecture Freeze** would apply only if Persistence + Contract planes were removed, or AI were allowed to write engineering truth — **v3 does neither**.

Gen5–Gen9 **do not require fundamental redesign** under this freeze. They extend Persistence (memory, search), Projection (AI-assisted views), and Compute (agents) — they do not replace the Snapshot → Report → Projection spine.

---

## Brutally honest bottom line

The Face of Venruk is the **right strategic bet**. v3 is **implementation-ready at the architecture level**, not at the code level.

What would still fail without P0:

1. Letting workspace and report duplicate fields (today's ScanResult drift, repeated).
2. Building React before ScanReport schema is law.
3. Keeping widgets inside the domain model.
4. Underserving compliance and PR-context personas.

When P0 artifacts exist, this becomes a **9/10 architecture** capable of carrying Venruk through Gen9.

---

## Related documents

| Document | Relationship |
|----------|--------------|
| [FACE_OF_VENRUK_INDEX.md](./FACE_OF_VENRUK_INDEX.md) | **Start here** — nickname lookup |
| [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](./ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) | Pre-freeze deep review (7.2/10) |
| [../../future_native_engine_plans.md](../../future_native_engine_plans.md) | Native scanner growth (Compute plane) |
| [../03-integration/phase5/ENGINEERING_WORKSPACE.md](../03-integration/phase5/ENGINEERING_WORKSPACE.md) | Phase 5 module spec |
| ADR-012 | WorkspaceService seam |

---

*ARB sign-off recorded: 2026-06-28. Wave B not started.*

---

## 17. Implementation record (Face foundation sprint)

**Status:** P0 foundation implemented in code — **architecture frozen and implementation-ready** for Phase 5 Face surfaces. Wave B not started.

### Updated pipeline (as implemented)

```
Repository → Compute Plane (frozen)
          → IntelligenceSnapshot (.venruk/store/snapshots/)
          → EngineeringWorkspace (workspace/2.0, presentation-free)
          → Engineering Intelligence Services (grouped bundle)
          → ProjectionBuilder → ViewDTO + WidgetDTO
          → ReadModelCache
          → FaceService / REST / MCP / CLI / Web shell
          → ScanReport v1 → Renderers (json, md, html, terminal)
```

### P0 refinement status

| # | Refinement | Status |
|---|------------|--------|
| P0-1 | Remove widgets from `EngineeringWorkspace` | **Done** — `snapshot_id` only; projections own widgets |
| P0-2 | Snapshot → ScanReport → Projection triangle | **Done** — `FaceService` orchestrates; triangle documented here |
| P0-3 | ScanReport JSON Schema v1 + `ReportProfile` | **Done** — `contracts/scan_report/schema_v1.json` |
| P0-4 | Persona entry points | **Partial** — `ViewKind.PULL_REQUEST`; tab registry for Overview/Engineering/Security/… |
| P0-5 | Deprecate `ScanResult`-as-report-source | **Done** — `generate_face_report()` primary; legacy shim with `DeprecationWarning` |

### New packages (implemented)

| Package | Role |
|---------|------|
| `contracts/` | `IntelligenceSnapshot`, `ScanReport` v1, canonical vs derived |
| `intelligence/services/` | Grouped deterministic intelligence bundle |
| `intelligence/trends.py` | Trend derivation from snapshot history |
| `projections/` | `ProjectionBuilder`, `ReadModelCache`, `ProjectionRegistry` |
| `app/face_service.py` | Production Face pipeline seam |
| `reports/scan_report_renderer.py` | ScanReport → export formats (no analysis) |

### Migration summary

- `workspace/dashboard.py`, `workspace/analytics.py` → deprecated shims to projections
- `DashboardKind` re-exported from `projections.models` (not workspace domain)
- REST: `/api/workspace`, `/api/workspace/view/{kind}`, `/api/workspace/report`, `/api/workspace/trends`
- MCP: `venruk_scan_report`, `venruk_workspace_view` (View DTOs only)
- CLI: `venruk report generate` uses `generate_face_report()` + ScanReport
- Legacy `generate_report(ScanResult)` retained for compatibility until Wave B

### Technical debt resolved

- Widgets removed from persisted workspace model
- Projection cache renamed to **Read Model Cache**
- Public contract plane introduced (`ScanReport` v1)
- Circular import between workspace ↔ face resolved via lazy imports

### Intentional deferrals (not this sprint)

- Wave B / MRP-05 / `check-full`
- Phase 6: Decision Records, Capability IDs, Capability Packs
- Gen5–Gen9 features (extension points reserved on snapshot)
- Full widget catalog per tab (shell + typed renderers only)
- SARIF export via ScanReport (legacy SARIF shim remains)
- PDF renderer
- Fleet materialization tiers (hot/warm/cold)
- Event bus RFC (names reserved in architecture)

### Final certification (updated)

**Face of Venruk Architecture Freeze v3 — remaining checklist implemented** (Wave B not started).

| Checklist item | Status |
|----------------|--------|
| Trend Store + Scan Event Log + lifecycle hooks | **Done** |
| Diff Engine | **Done** (`workspace/diff.py`) |
| Split intel services | **Done** (repository, engineering, delivery, risk, recommendations) |
| Surface migration (scan/PR/IDE/TUI) | **Done** |
| SARIF + PDF via ScanReport | **Done** |
| P0-4 persona routing | **Done** |
| Widget catalog per tab | **Done** (registry + catalog + API) |
| Event model + cache invalidation | **Done** |
| Docs sync | **Done** |

**Face of Venruk is fully frozen and production-ready** for Phase 5 surface expansion. Wave B / MRP-05 intentionally not started.

---

## 18. Face S10 Release Candidate (2026-06-29)

**Status:** Face static experience (Session 1 of 3) — **S10 complete on `dev`**.

### Delivered in S10

| Area | Outcome |
|------|---------|
| Modes | **10** static sidebar modes (Workflow amendment between Compliance and Trends) |
| Engineering hero | 4-block IA: Brief · Queue \| Delta + Debt + Strip + Recommendations |
| UX polish | Time-aware brief (scan-time) · density-aware Decision Queue · severity colours · ⌘K palette |
| Quality gates | axe-core WCAG green · bundle ≤ 150 kB (~111 kB) · `npm run test:s10` |
| Freshness | `data_freshness` on meta API + `FreshnessBadge` (fresh/warn/stale) |
| Responsive | Icon sidebar < 1280px · mobile drawer layout < 768px |

### Certification

See [FACE_S10_RC.md](../05-face(B)/FACE_S10_RC.md) for laws audit, persona gates, and sign-off record.

**Part 1 Face RC:** approved for tag. Foundation (Part 2) may proceed; 2031 (Part 3) remains blocked until Foundation RC.
