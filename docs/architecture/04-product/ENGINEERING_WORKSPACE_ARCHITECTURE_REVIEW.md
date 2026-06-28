# Architecture Review — Venruk Engineering Workspace ("The Face of Venruk")

> **Newer doc:** Final ARB sign-off → [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md)  
> **Find any Face doc:** [FACE_OF_VENRUK_INDEX.md](./FACE_OF_VENRUK_INDEX.md)

**Status:** Design review (pre-implementation)  
**Date:** 2026-06-27  
**Reviewer stance:** Principal Architect / CTO product review  
**Scope:** Proposal review only — no implementation  
**Gate:** Must be resolved before Wave B (MRP-05) implementation begins  

**Related docs:**

- [ENGINEERING_WORKSPACE.md](../03-integration/phase5/ENGINEERING_WORKSPACE.md)
- [DASHBOARD_PLATFORM.md](../03-integration/phase5/DASHBOARD_PLATFORM.md)
- [VENRUK_PRODUCT_ARCHITECTURE.md](./VENRUK_PRODUCT_ARCHITECTURE.md)
- ADR-012 WorkspaceService seam

**Ground truth (codebase at review time):** `EngineeringWorkspace`, `DashboardKind` projections, and `WorkspaceService` exist; `src/venruk/reports/` still renders from `ScanResult`. The proposal is directionally right but under-specified for enterprise scale and over-simplified in a few dangerous places.

---

## Executive Summary

The vision — *Engineering Intelligence, not another scanner dashboard* — is correct and aligns with Venruk's moat (correlation, reachability, recommendations, governance). The two-layer idea (**domain workspace → transport report → renderers**) is the right instinct.

What is **not yet world-class**:

1. **Two canonical models without a third "contract" layer** will recreate today's split-brain (`ScanResult` reports vs `EngineeringWorkspace` dashboards).
2. **"JSON is canonical, everything regenerates"** is incomplete without schema versioning, provenance, and materialized projections for fleet scale.
3. **Workspace projections are a good start but miss personas** (auditor, CISO evidence, developer PR context, platform SRE).
4. **React consuming `report.json` directly** is a trap for cloud; fine for offline CLI export, wrong as the primary web architecture.
5. **"Repository Health" as the hero KPI** risks becoming a vanity score — Venruk should lead with **decision artifacts**, not grades.

**Overall proposal score: 7.2 / 10** — strong vision, incomplete architecture for 10-year survival.

---

## 1. Product Vision (Metrics → Decisions → Workflow)

### Overall assessment

Excellent north star. Correctly reframes Venruk away from scanner UX and toward engineering decisions. This is the right "face" narrative for Gen5–Gen10.

### Strengths

- Clear differentiation from Semgrep/Snyk/Sonar "finding lists."
- Workflow ladder (metrics → intelligence → decisions) matches buyer psychology (dev → EM → exec).
- Consistent with frozen platform constitution: intelligence is computed upstream.

### Weaknesses

- **"Engineering Workspace" vs "Dashboard"** naming collision — developers hear "workspace" as IDE; executives hear "dashboard" as BI. Need a product name layer (`Venruk Workspace`, `Engineering Brief`, `Intelligence Console`).
- Vision describes outcomes but not **moments** — when does a user open this? (PR review, weekly EM sync, incident, audit, board prep). Without journey mapping, you'll build a generic portal.

### Missing capabilities

- **Intent-aware entry points:** PR mode, repo mode, fleet mode, audit mode — same model, different default projection and density.
- **Decision records:** what was recommended, what was accepted/overridden, by whom — critical for enterprise and auditors.
- **Comparative context:** vs last scan, vs org baseline, vs industry benchmark — "trend" is mentioned but not specified as first-class data.

### Scalability concerns

Vision scales conceptually; without event-sourced decision history, fleet comparisons become expensive recompute jobs.

### Enterprise-readiness

Executives will ask: *"What changed since last week and what did we do about it?"* Vision doesn't yet promise that answer.

### UX/DX improvements

Define **three default landing experiences** by deployment profile (solo / team / enterprise), not one mega-dashboard.

### Performance

Not applicable at vision layer — but "everything on first screen" is a performance anti-pattern at fleet scale.

### Security

Enterprise buyers will ask whether intelligence briefs leak cross-repo data in multi-tenant cloud — vision silent on tenant boundaries.

### Maintainability

High — if product vocabulary is fixed early.

### Future-proofing

Strong if decision/workflow artifacts become as important as findings.

### Aligns with Venruk vision?

**Yes — 9/10**

### Recommendations

- Add **"Moments, not metrics"** to the vision doc: PR gate, weekly engineering review, security review, audit export, fleet standup.
- Introduce a user-facing name: **Venruk Intelligence Console** (web) + **Venruk Brief** (CLI/Markdown/PDF).

### Score: **8.5 / 10**

---

## 2. Current Problems (coupling, duplication)

### Overall assessment

Accurate diagnosis. The codebase confirms it: `generate_report(ScanResult)` vs `EngineeringWorkspace` + `render_dashboard()` are parallel paths.

### Strengths

- Correctly identifies renderer/analysis coupling as tech debt.
- Matches PQP findings and Wave B engineering discipline.

### Weaknesses

- Problem statement is **implementation-centric**, not **contract-centric**. The real issue is: *no stable, versioned public contract for "what Venruk tells the world."*

### Missing capabilities

- Explicit **deprecation plan** for ScanResult-as-report-source.
- **Compatibility matrix:** which surfaces must stay stable for enterprise SLAs (SARIF for CI, JSON for store, workspace for UI).

### Recommendations

- Declare **ScanReport v1** as the only external artifact; `ScanResult` becomes internal pipeline DTO.
- Publish a **surface compatibility RFC** before Wave B implementation.

### Score: **8 / 10**

---

## 3. Proposed Direction — `EngineeringWorkspace` → `ScanReport` → Renderers

### Overall assessment

**Directionally correct, architecturally incomplete.** `EngineeringWorkspace` already exists; inventing `ScanReport` without precise boundaries risks two half-canonical models.

### Strengths

- Clean separation: compute once, render many — "build once, render everywhere."
- Renderers as pure functions of canonical data — testable, MCP-friendly.
- Aligns with ADR-012 WorkspaceService seam.

### Weaknesses

- **EngineeringWorkspace is not purely domain — it already embeds presentation** (`dashboards: tuple[DashboardModel]` built in builder). That violates the rule ("no renderer computes analysis") because dashboard widget assembly is presentation logic living in the domain aggregate.
- **ScanReport vs EngineeringWorkspace overlap:** both would carry findings, health, recommendations, scores. Without strict rules, teams will duplicate fields and drift.

### Missing architectural layer — critical

A **third layer** is required:

```
IntelligenceSnapshot (immutable, persisted, versioned)
        ↓
EngineeringWorkspace (read model / aggregate for a point in time)
        ↓
ScanReport (versioned interchange contract — external API)
        ↓
ViewProjections (Executive, Security, … — derived, cacheable)
        ↓
Renderers (CLI, HTML, SARIF, …)
```

Without **IntelligenceSnapshot** (or equivalent persisted canonical blob in the store), "regenerate everything from JSON" breaks when workspace schema evolves.

### Scalability concerns

Materializing full workspace per repo per scan × thousands of repos × historical retention = storage + query explosion. Need **tiered materialization**: hot summary, warm report, cold archive.

### Enterprise-readiness

Auditors need **immutable report with signature/hash** — `content_hash` on workspace today is a good seed, not yet a report contract.

### UX/DX

Developers need **stable JSON schema docs** and TypeScript/OpenAPI generation from ScanReport — not mentioned.

### Performance

Renderer-only pipeline is fast only if ScanReport is **pre-denormalized** for each projection — don't force React to derive fleet rollups client-side.

### Security

ScanReport must support **field-level redaction profiles** (developer vs auditor vs exec) — same report root, different export filters.

### Maintainability

Two models OK if:

- **Workspace** = internal composition
- **ScanReport** = external contract
- Never expose workspace directly to cloud clients without version pinning

### Future-proofing

Gen10 survival requires **schema versioning** (`scan_report/2.0`) and backward-compatible projection adapters.

### Aligns with vision?

**Yes, with caveats — 7.5/10**

### Recommendations

1. **Split presentation out of EngineeringWorkspace** — workspace holds intelligence; projections build dashboard widgets.
2. Define **ScanReport as the only public serialized artifact** with OpenAPI + JSON Schema registry.
3. Persist **IntelligenceSnapshot** in store; ScanReport is a deterministic export function `snapshot → report`.
4. Add **ReportProfile** enum: `developer`, `security`, `executive`, `compliance`, `sarif`, `minimal`.

### Score: **7 / 10**

---

## 4. Workspace Views (Executive / Engineering / Security / Platform)

### Overall assessment

Good **information architecture skeleton**. Partially implemented (`DashboardKind`). Too coarse for the full persona list.

### Strengths

- Same intelligence, multiple lenses — correct multi-audience pattern.
- Maps to existing code paths (`render_dashboard_view`, MCP tools).

### Weaknesses

- **Missing views:** Compliance/Audit, Developer/PR, Architect, CISO evidence pack, Fleet SRE.
- **Platform vs Fleet** overlap — code already has `FLEET`, `PLATFORM`, `TRENDS`, `COMPLIANCE`, `POLICY`; proposal under-lists what exists and doesn't unify taxonomy.
- Widget model (`{"type": "cto_score"}`) has **no schema registry** — every new widget is ad hoc JSON.

### Missing capabilities

- **Density modes:** summary / standard / forensic — same view, different depth.
- **Narrative layer:** Engineering Intelligence Brief as structured object — not just widget bags.
- **Cross-view deep links:** exec card → security evidence → file/line → reachability path.

### Scalability concerns

Fleet/platform views need **pre-aggregated rollups** — cannot rebuild from N workspace JSON blobs on each page load.

### Enterprise-readiness

CISO/compliance want **control mapping** (SOC2, ISO, PCI) — a projection, not a separate product.

### Recommendations

- Adopt **View Projection API**: `GET /views/{kind}?density=summary&profile=enterprise`
- Define **Widget Catalog RFC** — typed widget schemas, versioned.
- Merge Platform + Fleet under **Organizational Intelligence** with sub-tabs.

### Score: **6.5 / 10**

---

## 5. Dashboard Philosophy (decision-first, not metric-first)

### Overall assessment

**Strongest part of the proposal.** This is Venruk's competitive story. Still needs operational definition — how "next sprint priorities" are computed and governed.

### Strengths

- Shifts from lint-count vanity to actionable intelligence.
- Matches correlation/reachability moat.
- Natural home for recommendations + effort estimates + auto-fix.

### Weaknesses

- **"Estimated Engineering Effort"** is dangerous if heuristic — enterprises will challenge numbers; needs confidence + provenance.
- **"Top Correlated Risks"** requires explainability UI — rule ID is not enough; need attack path visualization contract.
- First screen lists **10 hero elements** — dashboard clutter; violates "fast and intuitive."

### Missing capabilities

- **Action queue** with workflow states (new / triaged / in progress / accepted risk / fixed verified).
- **Why now?** scoring breakdown visible in one click.
- **Negative space:** what improved since last scan (celebrate wins — drives adoption).

### Recommendations

Hero screen = **4 blocks max:**

1. Engineering Brief (narrative)
2. Decision Queue (top 5 actions)
3. Risk Trend (delta)
4. Health Context (supporting, not hero)

Every recommendation requires `{id, title, rationale, evidence_refs[], confidence, effort_band, owners[]}`.

### Score: **8 / 10**

---

## 6. Reporting Architecture & Renderers

### Overall assessment

Classic **ports and adapters** — sound pattern. Renderer list mixes **interchange formats** (SARIF, JSON) with **experience surfaces** (CLI, React, MCP) — not the same layer.

### Strengths

- Renderer isolation enables parallel surface development.
- SARIF + JSON for CI/automation is mandatory for enterprise.

### Weaknesses

- **SARIF is not a dashboard** — findings interchange format.
- **PDF/Markdown** are export channels, not primary experiences.
- **Terminal renderer** needs **TTY vs structured** split (rich human output vs `--format json`).

### Recommendations

Split renderers into:

| Layer | Examples |
|---|---|
| **Interchange adapters** | JSON Schema report, SARIF, STIX (future) |
| **Experience renderers** | TUI, Web, IDE webview, MCP tool payloads |
| **Export templates** | Markdown, PDF, GitHub comment |

### Score: **7 / 10**

---

## 7. JSON Strategy ("store only report.json")

### Overall assessment

**Partially wrong as stated — risky for long-term evolution.**

### Strengths

- Single regeneration source simplifies CI artifacts and cloud sync.
- Matches atomic write patterns in existing reports module.

### Weaknesses

- **Schema evolution:** storing only denormalized report.json means ScanReport v2 cannot rebuild new views from old artifacts without upstream snapshot.
- **Lossy compression:** if report.json omits graph/reachability evidence, advanced views cannot be rebuilt later.
- **Fleet analytics:** querying JSON files across 5,000 repos is not a database strategy.

### Recommendations

- Store **versioned IntelligenceSnapshot** (internal canonical).
- Emit **ScanReport** as derived export.
- For cloud: **PostgreSQL + object storage**, not file-only.

### Score: **5.5 / 10**

---

## 8. React Architecture

### Overall assessment

Folder layout is fine. **Data ingestion choice is the critical flaw.**

### Strengths

- "No engineering logic in components" — correct.
- Component list maps well to projections.

### Weaknesses

- **`report.json` direct consumption in cloud** bypasses auth, tenancy, pagination, partial fetch, realtime updates.
- Missing: design system, accessibility contract, virtualization for large finding sets.

### Recommendations

| Context | Source |
|---|---|
| CLI / air-gapped | `scan_report.json` file |
| Web cloud | Versioned REST/BFF (`/v1/repos/{id}/workspace/views/{kind}`) |
| VS Code webview | Lightweight REST + cached snapshot |
| MCP | Tool payloads from ScanReport profile `mcp` |

React should consume **typed view DTOs**, never raw pipeline objects.

### Score: **6 / 10**

---

## 9. Design Principles (differentiation)

### Overall assessment

Strong and authentic to Venruk.

### Weaknesses

- No principle about **trust/explainability** — mandatory for AI-assisted briefs (Gen4).

### Recommendations

Add principles:

- **"Show your work"** — every priority links to evidence.
- **"Same truth everywhere"** — hash-verifiable reports across surfaces.
- **"Progressive disclosure"** — summary by default, forensic on demand.

### Score: **8.5 / 10**

---

## Answers to Ten Specific Questions

### 1. Is `EngineeringWorkspace` the correct canonical domain model?

**Partially.** Correct **read-model aggregate for presentation**, not canonical persisted truth. Today it mixes domain summaries with pre-built dashboard widgets — tighten it.

**Better:** `IntelligenceSnapshot` (persisted) → `EngineeringWorkspace` (in-memory aggregate) → projections.

### 2. Should `ScanReport` exist separately?

**Yes — absolutely.**

- **Workspace** = internal, evolvable, rich.
- **ScanReport** = external contract, versioned, stability-guaranteed, redaction-aware.

### 3. Is the renderer architecture correct?

**Conceptually yes, taxonomy no.** Split interchange adapters vs experience renderers vs export templates.

### 4. Should React consume REST or `report.json` directly?

**REST/BFF for cloud; file only for offline/CLI/GitHub Actions artifacts.**

### 5. Are workspace projections correct?

**Good seed, incomplete persona coverage.** Add Compliance/Audit, PR/Developer, Architect topology, CISO evidence.

### 6. Missing architectural layer?

**Yes:**

- IntelligenceSnapshot (persisted canonical)
- View Projection Service (cacheable)
- Widget Schema Registry
- Report Schema Registry + versioning
- Decision/Action workflow store
- Materialization tiering for fleet scale

### 7. Is Repository Health the right primary KPI?

**No — not alone.** Lead with Decision Queue severity, risk delta, governance posture. Health score is supporting context.

### 8. What would GitHub / Datadog / Linear / Grafana do differently?

| Platform | Pattern Venruk should steal |
|---|---|
| **GitHub** | Contextual embed — intelligence in PR/commit checks, not only a portal |
| **Datadog** | Unified entity model + time-series trends + SLO-style thresholds |
| **Linear** | Action queue as product — findings become trackable issues |
| **Grafana** | Pluggable panel types with schema — widget catalog discipline |

Venruk's unique angle: **correlation + reachability narratives** in one product.

### 9. Scales to thousands of repositories?

**Not as proposed.** Needs OLAP rollups, org-level materialized views, async pipeline, paginated query APIs.

### 10. Survives Generation 10?

**Only with schema versioning, snapshot persistence, and projection adapters.**

---

## Cross-Cutting Concerns

### Security

- Multi-tenant redaction profiles on ScanReport exports
- Signed reports for auditors
- MCP/REST must not expose full graph without authorization
- SARIF export separate from executive brief (different leakage surface)

### Accessibility

- Web dashboard needs WCAG 2.2 AA plan
- CLI needs structured `--format json` fallback
- Color-only severity encoding is an anti-pattern

### Maintainability

- Widget type strings without JSON Schema = long-term debt
- Introduce **contract tests**: snapshot → report → each renderer golden files

### Future-proofing (Gen5–Gen10)

- Copilot/Gen4 briefs must cite ScanReport evidence IDs
- Autonomous actions (Gen5) consume **Decision Queue**, not raw findings
- Marketplace widgets require Widget Catalog with sandbox rules

---

## What Must Change Before Implementation

| Priority | Change | Why |
|---|---|---|
| P0 | Define **ScanReport v1 JSON Schema** + OpenAPI | External contract before React |
| P0 | Split **snapshot vs report vs projection** | Prevent second split-brain |
| P0 | Remove dashboard widget assembly from domain builder | Keep workspace pure |
| P1 | Widget Catalog + Projection API spec | Scale UI/MCP consistently |
| P1 | Persona/journey map with 4 landing modes | Avoid cluttered universal homepage |
| P1 | Fleet materialization strategy | Enterprise scale |
| P2 | Decision Queue + workflow states | Differentiation vs dashboards |
| P2 | Redaction/signature story for compliance | CISO/auditor adoption |

---

## Suggested Target Architecture (evolved proposal)

```mermaid
flowchart TB
    subgraph compute [Compute Plane - FROZEN]
        Scan[Scan Pipeline]
        Corr[Correlation]
        Gov[Governance]
        Risk[Risk / Reachability]
    end

    subgraph persist [Persistence]
        Snap[IntelligenceSnapshot vN]
        Store[(Intelligence Store)]
        Actions[(Decision / Action Log)]
    end

    subgraph read [Read Plane]
        WS[EngineeringWorkspace aggregate]
        Proj[View Projection Service]
        SR[ScanReport export]
    end

    subgraph surfaces [Surfaces - Render Only]
        CLI[Terminal / TUI]
        MD[Markdown / PDF]
        Web[React Console]
        IDE[VS Code Webview]
        MCP[MCP Tools]
        API[REST / BFF]
        SARIF[SARIF Adapter]
    end

    Scan --> Corr --> Gov --> Risk
    Risk --> Snap --> Store
    Snap --> WS
    Snap --> SR
    WS --> Proj
    SR --> API
    Proj --> Web
    Proj --> CLI
    Proj --> IDE
    Proj --> MCP
    SR --> SARIF
    SR --> MD
    Actions --> Proj
```

---

## Final Scores

| Section | Score |
|---|---|
| Product vision | 8.5 |
| Problem diagnosis | 8.0 |
| Workspace → ScanReport → Renderers | 7.0 |
| Workspace projections | 6.5 |
| Dashboard philosophy | 8.0 |
| Reporting / renderers | 7.0 |
| JSON-only persistence | 5.5 |
| React architecture | 6.0 |
| Design principles | 8.5 |
| **Overall proposal** | **7.2 / 10** |

---

## Brutally Honest Bottom Line

You are **not wrong** to make the Engineering Workspace the face of Venruk. The codebase already started building it — that's ahead of many competitors.

What would prevent this from becoming world-class:

1. **Treating JSON as the only canonical artifact** — regret likely within 18 months.
2. **Letting workspace and report duplicate the same fields** — ScanResult vs Workspace drift today; don't create a third mess.
3. **Building "a dashboard" instead of a decision system** — Linear won partly by being an action queue, not a chart wall.
4. **Starting React before the ScanReport schema is law** — frontend becomes the accidental spec.
5. **Underserving compliance and PR-context personas** — enterprise deals die here.

**Verdict:** Approve the **direction**, reject **implementation readiness**. Before Wave B (MRP-05), complete:

1. ScanReport JSON Schema v1  
2. IntelligenceSnapshot vs ScanReport RFC  
3. View Projection + Widget Catalog RFC  
4. Persona/journey map + 4-block hero IA  
5. Fleet materialization sketch  

When those five exist, this becomes a **9/10 architecture** capable of carrying Venruk to Gen10.

---

## Pre–Wave B Design Artifacts (recommended next steps)

| Artifact | Owner | Blocks |
|---|---|---|
| `ScanReport` JSON Schema v1 | Architecture | React, REST, MCP payloads |
| IntelligenceSnapshot vs ScanReport RFC | Architecture | Store persistence, migration |
| View Projection + Widget Catalog RFC | Product + FE | Dashboard, IDE, CLI TUI |
| Persona / journey map | Product | IA, landing experiences |
| Fleet materialization sketch | Platform | Enterprise scale |

**Do not begin Wave B platform hardening until P0 artifacts are drafted and reviewed.**
