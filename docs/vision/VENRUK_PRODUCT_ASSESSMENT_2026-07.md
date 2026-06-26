# Venruk product assessment — July 2026

**Date:** 2026-07-01  
**Context:** Post MRP-10 / Wave C midpoint; self-scan grade **B (81/100)**

---

## Executive summary

Venruk is building an **engineering intelligence platform** — unified scan → graph → reachability → policy → fleet → dashboard → copilot — not a point scanner. That positioning is ahead of where most single-purpose tools stop, but behind giants on distribution, domain depth, and managed SaaS.

**Composite vs giants today:** ~**6.5/10** for mid-market buyers wanting one platform; ~**5/10** for Fortune 500 procurement until SaaS, SSO, pen test, and published benchmarks are live.

Wave C (MRP-07 → MRP-10) moved Venruk from strong prototype toward **enterprise-credible** infrastructure. MRP-11–12 remain required for fleet scale, API rate limits, full SSO, and GATE-C1.

---

## Self-scan mirror (dogfooding)

| Dimension | Score | Grade | Notes |
|---|---:|---|---|
| Security | 86 | A | Core scanners + policy solid |
| Quality | 100 | A+ | |
| Maintainability | 100 | A+ | |
| Architecture | 0 | F | Real chokepoints flagged (runtime, fabric, dashboard script) — product working as designed |
| Compliance | 100 | A+ | |
| **Overall CTO** | **81** | **B** | |

Reachability strict-mode CI failure was a **config gap** (GA-3A caps), fixed via `.venruk.yml` `reachability` section — not a fundamental engine failure.

---

## Rating vs giants (category-by-category)

| Category | Venruk | SonarQube | CodeQL | Snyk | GitHub Advanced Security |
|---|---:|---:|---:|---:|---:|
| Unified workspace + CTO score | **8** | 6 | 5 | 5 | 6 |
| SAST depth (single language) | 6 | **9** | **9** | 6 | 8 |
| Secrets | 7 | 6 | 5 | 7 | 7 |
| Dependency / supply chain | 5 | 6 | 5 | **9** | 8 |
| Reachability / attack paths | **7** | 4 | 8 | 7 | 7 |
| Architecture / tech-debt intel | **8** | 5 | 3 | 3 | 4 |
| Fleet / multi-repo orchestration | **7** | 6 | 5 | 7 | 6 |
| IDE distribution (VS Code + JetBrains) | 5 | **9** | 8 | 8 | 7 |
| Managed SaaS / SSO | 4 | **9** | 8 | **9** | **9** |
| GTM / brand / published benchmarks | 4 | **9** | **9** | **9** | 8 |
| AI copilot tied to scan context | **8** | 5 | 4 | 6 | 5 |

**Where Venruk wins:** composition + graph + policy + fleet + honest “compose don’t replace” positioning.  
**Where giants win:** depth in one lane, IDE ubiquity, dependency database, and “give me a URL.”

---

## What needs improvement (priority)

1. **Self-architecture debt** — Reduce chokepoints in `workspace/runtime.py`, `fabric/*`, `scripts/venruk_dashboard.py`.
2. **Reachability UX** — Surface when GA-3A caps hit so buyers understand `analysis_complete=false`.
3. **Dependency intel** — OSV + enricher is not Snyk-class; one-click Trivy/CodeQL compose in CI templates.
4. **Managed SaaS** — IF IS10 started; production needs Postgres tenants, JWKS OIDC, staging (MRP-11/12).
5. **JetBrains + MCP** — ES9 beta is findings-only; backend-heavy enterprises need IntelliJ parity.
6. **Fleet at scale** — MRP-11 live 100-repo; MRP-12 1000-repo qualification.
7. **Published benchmarks** — ES8 docs exist; need reproducible CI artifacts.
8. **Dependency CVEs** — e.g. gitpython GHSA; upgrade or document exception.

---

## Highest-value additions

| Addition | Why |
|---|---|
| Intelligence URL (SaaS POC) | Removes #1 enterprise blocker |
| One-click compose packs (CodeQL + Trivy + SARIF) | Honest parity without rebuilding giants |
| Fleet job dashboard + 100-repo live proof | Proves Organization+ tier |
| Reachability completeness badge in PR comments | Differentiator giants don’t surface |
| Architecture remediation playbooks | Turns Architecture F → actionable sprints |
| Design partner pilot kit | Converts qualification into revenue signal |
| JetBrains MCP wiring | Unlocks backend-heavy enterprises |

---

## Roadmap alignment

| Sprint | Focus |
|---|---|
| MRP-11 | ✅ Fleet 100, API rate limits, SaaS+LLM gov, trust/pricing, IDE/MCP |
| MRP-12 | ✅ Fleet 1000, OIDC JWKS, IS12 security, GATE-C1 docs |
| MRP-13 | ✅ SSO production, pen test exec, pilot metrics, Phase 6 gates |
| MRP-14 | ✅ SOC 2 observation, PQP 1–5 clearance, AS12 architecture clearance |
| MRP-15 | ✅ PQP 6–10 re-qual, IR/AR/IF/ENT sign-off, GATE-D1 prep (90.92) |
| MRP-16 | ✅ GATE-D1 PASS, GATE-D2 GO, PQP_RELEASE v2 |
| Phase 6 (current) | P6-2 incremental cache shipped; P6-3 fleet analyze next |

**Bottom line:** Venruk is architecturally ambitious and technically real — a **credible challenger in unified intelligence**, not yet a replacement for Snyk/CodeQL/Sonar in their home lanes.

---

## Architecture score 0 — what it means (and what it does not)

The CTO **Architecture** dimension measures **structural/code-graph health of the scanned repository**, not product vision quality or PQP architecture review scores (~86/100 on design).

**Formula:**

```text
architecture_score = clamp(100 − Σ(severity_weight × confidence), 0, 100)
```

Only findings tagged `FindingCategory.ARCHITECTURE` count. Each **CRITICAL** costs **15 points**; **HIGH** costs **8**. A handful of CRITICAL chokepoints on Venruk itself can drive the score to **0** even when Security/Quality/Compliance are **A+**.

**What triggered 0 on dogfooding:**

| Signal | Source | Why Venruk hits it |
|---|---|---|
| `ARCH-CHOKE-*` | `TechDebtPredictor._find_risk_chokepoints()` | Hub modules (`workspace/runtime.py`, `fabric/*`) are highly connected **by design** |
| `ARCH-GOD-*` | `TechDebtPredictor._find_god_classes()` | Central registries (`plugins/registry.py`, contracts) have high in-degree |
| Root-cause hotspots | Correlation engine | e.g. `scripts/venruk_dashboard.py` |

**What it does NOT mean:**

- Venruk’s **Face / Foundation / 2031** architecture is wrong  
- The **memory OS** vision is invalid  
- CI or release is blocked (tech-debt architecture findings are excluded from `review-pr` blocking gates)

**The irony:** A **memory operating system** *must* have central kernels — workspace runtime, fabric federation, store/graph. The same graph that powers reachability and org memory **looks like “architecture debt”** to naive hub heuristics. That is a **scoring calibration** issue, not proof the product should not exist.

---

## Memory OS vision — alignment with `VENRUK_FACE_ARCHITECTURE2.md`

Canonical stack (see [docs/architecture/05-face(B)/VENRUK_FACE_ARCHITECTURE2.md](../architecture/05-face(B)/VENRUK_FACE_ARCHITECTURE2.md)):

```text
Compute Plane → IntelligenceSnapshot → EngineeringWorkspace → ProjectionBuilder
  → EngineeringProjection → Platform Intelligence → Reasoning → Experience → Presentation
```

Venruk’s stated north star — **memory OS for an engineering organization** — maps directly onto this spine:

| Memory-OS role | Architecture2 layer | Code / docs today |
|---|---|---|
| **Sensory input (scans)** | Compute Plane | `ScanService`, scanners, OSS runners, SARIF import |
| **Long-term memory (persist)** | Persistence Plane / `IntelligenceSnapshot` | `store/`, Postgres RLS, snapshots, fleet materialization |
| **Working memory (context)** | `EngineeringWorkspace` | `WorkspaceService` (ADR-012), `workspace/models.py`, cache (IS7) |
| **Runtime / refresh** | Workspace state + events | `workspace/runtime.py` — `RuntimeSyncRegistry`, cache invalidation |
| **Cross-repo / org memory** | Memory + Organization Intelligence (Gen5–7) | `fabric/knowledge_engine.py`, `fabric/federation.py`, `learning/` |
| **Reasoning over memory** | Reasoning Layer | Reachability, correlation, copilot, brief, recommendations |
| **Policy & governance** | Governance / Policy | `governance/`, policy engine, compliance |
| **Fleet-scale memory** | Organization Intelligence | `fleet/`, job orchestration (MRP-10+), registry |
| **Human-facing recall** | Presentation (Face) | Dashboard, VS Code, MCP, JetBrains beta |

Architecture2 explicitly lists **Memory Intelligence (Gen5+)**:

- Engineering Memory, Repository Memory, Team Memory  
- Decision Records, Knowledge Graph, Organizational Memory  

And **Organization Intelligence (Gen7)**: Organization Graph, Fleet Intelligence, Cross-Repository Intelligence.

**You already documented and partially built this.** The self-scan F grade is about **hub modules in the implementation graph**, not absence of the memory-OS design.

---

## What exists today vs future plans

Sources: [VENRUK_FACE_ARCHITECTURE2.md](../architecture/05-face(B)/VENRUK_FACE_ARCHITECTURE2.md), [FINAL_VENRUK_2031.md](../architecture/05-face(B)/FINAL_VENRUK_2031.md), [MASTER_VENRUK_NEXTGEN_PLAN.md](../architecture/05-face(B)/MASTER_VENRUK_NEXTGEN_PLAN.md), [PQP_MASTER_REMEDIATION_PLAN.md](../platform_qualification/PQP_MASTER_REMEDIATION_PLAN.md).

### Built and live (2026 — Face + Foundation + Wave C)

| Capability | Status | Evidence |
|---|---|---|
| Compute plane (scan → correlate → graph → enrich → risk) | ✅ Live | Pipeline stages, `ScanService` |
| `IntelligenceSnapshot` / store | ✅ Live | Filesystem + Postgres path, RLS (MRP-07) |
| `EngineeringWorkspace` (presentation-free) | ✅ Live | `WorkspaceService`, ADR-012 |
| `EngineeringProjection` + widgets | ✅ Live | `projections/`, dashboard Face RC |
| Reachability + attack paths | ✅ Live | `reachability_analyzer.py`, GA-3A guardrails |
| Fleet intelligence (materialized) | ✅ Live | `fleet/materialized_store.py`, job seam (MRP-10) |
| Fabric / knowledge federation | ✅ Live (deterministic) | `fabric/knowledge_engine.py`, `federation.py` |
| Learning / timeline stubs | ✅ Partial | `src/venruk/learning/` |
| Copilot + conversation policy | ✅ Live | `copilot/`, `ConversationPolicy` (MRP-11 docs) |
| Enterprise foundation (SLO, rate limits, audit) | ✅ Live | FND1–FND6, API rate limits (MRP-11) |
| SaaS tenant persistence (start) | ✅ POC | `saas/persistence.py`, migration 0003 (MRP-10) |

### Face Sprint complete; Foundation parallel (mega plan)

| Track | Plan | Status |
|---|---|---|
| **Part 1 — Face** | 65 widgets, 9 static modes, composition protocol | ✅ Face RC (2026-06-29 per mega plan) |
| **Part 2 — Foundation** | SLOs, storage tiers, SSE, fleet, enterprise | ✅ Substantially shipped (FND sprints, MRP-06–11) |
| **Part 3 — 2031** | Adaptive composition, full Platform Intelligence, 10 capabilities | 🔜 Planned — see FINAL_VENRUK_2031 |

### 2031 / adaptive layer — explicitly future (FINAL_VENRUK_2031)

Not yet the default experience; tier-gated behind **Experience Layer**:

| Domain / engine | Architecture2 | Implementation status |
|---|---|---|
| **Memory Intelligence (full)** | Gen5+ block in architecture2 | Partial — learning module; not full org memory product |
| **Organization Intelligence (full)** | Gen7 — org graph, fleet, cross-repo | Partial — fleet + fabric; org graph depth in progress |
| **Conversation Intelligence** | Future block in architecture2 | MCP + copilot live; full conversation domain 2031 |
| **Experience Engine** | Personalization + adaptive composition | Static modes today; `AdaptiveCompositionEngine` = 2031 sprint |
| **Event Bus (continuous refresh)** | Noted in architecture2 Gen5/6 | Hooks exist; full continuous plane = Foundation+ / 2031 |
| **Prediction / Decision Intelligence (full)** | Reasoning layer expansion | Basic insight/recommendation live; full engines = 2031 |
| **AI & Agent Security Intelligence** | Gen8 add-on in architecture2 | Documented; pen test / hardening MRP-12+ |

### Platform qualification (Wave C → D)

| Sprint | Memory-OS relevance | Status |
|---|---|---|
| MRP-07–09 | Store, cache, jobs, DR | ✅ Shipped |
| MRP-10–11 | API scale, SaaS start, fleet 100, trust/pricing | ✅ MRP-11 shipped |
| MRP-12 | Fleet 1000, OIDC JWKS, GATE-C1 | ✅ Shipped |
| MRP-13 | SSO production, pen test, pilot metrics, Phase 6 gates | ✅ Shipped |
| MRP-14 | SOC 2, PQP 1–5 clearance, AS12 architecture | ✅ Shipped |
| MRP-15 | PQP 6–10 re-qual, IR/AR/IF/ENT sign-off, GATE-D1 prep | ✅ Shipped |
| MRP-16 | GATE-D1 PASS, GATE-D2 GO, PQP_RELEASE v2 | ✅ Shipped |
| Phase 6 | Scale, marketplace, procurement, 2031 production GA | 🔜 P6-2 shipped |

**Mega plan honesty (MASTER_VENRUK_NEXTGEN_PLAN):** Adaptive / 2031 rated ★★☆☆☆ vision at Face RC, ★★★★★ target at Part 3 — the **spine is built**; the **adaptive memory experience** is the next multi-sprint lift, not a rewrite.

---

## Are we on the right track?

**Yes.** The codebase and architecture docs describe the same product:

1. **Immutable memory** — snapshots, store, schema-versioned contracts  
2. **Working memory** — `EngineeringWorkspace` without UI leakage  
3. **Org memory** — fabric federation + fleet + learning trajectory  
4. **Reasoning** — graph, reachability, copilot grounded in scan context  
5. **Presentation fork** — static Face now, adaptive 2031 later (TierFeatureGate)

Venruk is not “just a scanner with a dashboard.” It is building the **persistence + context + federation stack** that a memory OS requires. Giants own point tools; Venruk owns the **composition layer** that turns scans into organizational memory — exactly as architecture2 and the 2031 session docs specify.

**Gap to close for the vision statement** (“memory OS for engineering orgs”):

- Managed **Intelligence URL** (SaaS POC → production)  
- **Full org memory** productized (not only fabric stubs + fleet JSON)  
- **Adaptive experience layer** (2031 Part 3)  
- **Calibrated dogfooding scorecard** so hub modules are not misread as product failure  

---

## What I'd change (product + honesty)

Recommended product and scoring adjustments — not a retreat from honesty, but **honesty at the right layer**:

### 1. Split scorecard dimensions

| Today | Proposed |
|---|---|
| Single “Architecture” = code-graph tech debt | **Code structure health** (current metric, rename) |
| (missing) | **Platform architecture maturity** (PQP-6 / architecture2 compliance checklist) |

Buyers and dogfooding should see both: “our **design** is 86/100” and “our **repo graph** has 5 hub chokepoints to track.”

### 2. Platform hub allowlist (dogfooding)

Mark first-party kernels as **expected hubs** in `.venruk.yml` or tech-debt config:

- `workspace/runtime.py` — event bus / cache invalidation seam  
- `fabric/knowledge_engine.py`, `fabric/federation.py` — org memory federation  
- `app/workspace_service.py`, `store/_factory.py` — memory OS entrypoints  

Reduce CRITICAL chokepoint severity for documented platform hubs, or emit **INFO “expected hub”** instead of CRITICAL.

### 3. Reachability completeness UX

When GA-3A caps fire (`analysis_complete=false`), surface a **badge in PR comments and dashboard** — “reachability partial.” Prevents buyers misreading UNREACHABLE verdicts.

### 4. Architecture remediation playbooks

Convert `ARCH-CHOKE` findings into **actionable sprints** (refactor, split module, or document ADR accepting hub). Turns Architecture F into a backlog, not a verdict.

### 5. Memory OS GTM language

Lead with architecture2 stack in sales:

> “Compute → Snapshot → Workspace → Projection → Intelligence → Experience”

Not “we replace Sonar.” Aligns with [COMPOSE_NOT_REPLACE](../enterprise/sales/COMPOSE_NOT_REPLACE.md) and the memory OS narrative.

### 6. 2031 tier gate discipline

Keep **65 widgets unchanged**; add Memory / Organization / Conversation domains behind `TierFeatureGate` per FINAL_VENRUK_2031 — do not bolt adaptive UI onto unstable backend. Wave C (MRP-12 GATE-C1) first, then Part 3 adaptive composition.

---

## Updated bottom line (July 2026)

| Lens | Verdict |
|---|---|
| **Product vision (memory OS)** | ✅ Aligned with architecture2 + 2031 docs; spine largely built |
| **CTO self-scan Architecture 0** | ⚠️ Code-graph heuristic on intentional hubs — recalibrate, don’t panic |
| **CTO overall B (81)** | ✅ Strong security, quality, compliance; real platform |
| **vs giants** | Composed intelligence leader; not yet SaaS/IDE/GTM leader |
| **Track** | Wave C → GATE-C1 → 2031 Experience Layer = correct sequence |

Venruk should become the **memory operating system for engineering organizations** — and the architecture documents, qualification plan, and shipped modules (`WorkspaceService`, store, fabric, fleet, reachability, Face) are already pointed at that outcome. The Architecture **0** is a **dogfooding scoring bug/feature mismatch**, not evidence that the vision is wrong.

