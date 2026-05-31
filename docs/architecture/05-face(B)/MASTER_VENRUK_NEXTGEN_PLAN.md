# Master Venruk Next-Gen Architecture Plan

## Mega Plan — Face · Foundation · 2031


| Field                        | Value                                                                                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Status**                   | **Planning — authoritative execution plan (all three parts)**                                                                                                |
| **Version**                  | nextgen-v2.0.0-mega                                                                                                                                          |
| **Date**                     | 2026-06-29                                                                                                                                                   |
| **Horizon**                  | 2026 Face RC → 2027 Foundation RC → 2028–2031 Adaptive Intelligence                                                                                          |
| **Governing law**            | [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md) — P0 **implemented**                                                              |
| **Supersedes for execution** | Ad-hoc prompts; sprint sequencing in [MASTER_VENRUK_FACE_REDEMPTION_PLAN.md](../05-face/MASTER_VENRUK_FACE_REDEMPTION_PLAN.md)                               |
| **Preserves**                | Freeze v3 spine · compute-plane freeze · existing `src/venruk/` layout                                                                                       |
| **Source sessions**          | [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md) · [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md) · [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) |
| **Frontend agreement**       | [VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md](./VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md) — **signed 2026-06-29** |


---

## Executive summary

Venruk is designed as a **product from the future**: an Adaptive Engineering Intelligence Workspace that evolves from a **static Face (2026)** through **enterprise Foundation (2027)** to a **2031 adaptive operating system** — without redesigning the spine approved in Architecture Freeze v3.

This mega plan merges:

- **Sonnet Face(B)** — layer depth, contracts, composition protocol, tier fork, 10 capabilities, human-control model  
- **Cursor MASTER redemption** — realistic sprint pacing, maturity model, enterprise domain sequencing  
- **Freeze v3 ARB** — immutable governing law for what is already built

**Three delivery tracks:**


| Track                   | Delivers                                                   | Team focus                               | Duration                                 |
| ----------------------- | ---------------------------------------------------------- | ---------------------------------------- | ---------------------------------------- |
| **Part 1 — Face**       | 65 widgets · 9 static modes · VDS · composition protocol   | Frontend + projections                   | ~24 weeks                                |
| **Part 2 — Foundation** | SLOs · storage tiers · SSE · fleet · enterprise            | Backend · DevOps · Security · Compliance | ~20 weeks *(parallel with Face backend)* |
| **Part 3 — 2031**       | Adaptive composition · 10 capabilities · full intelligence | Full stack · AI · Security               | ~28 weeks                                |


**Total sequential critical path:** ~52 weeks. **With parallel Foundation:** ~44 weeks to 2031 RC.

---

## Governance — 25-person architecture board

Planning assumes a cross-functional team acting as an internal ARB:


| Role                         | Count | Owns in this plan                                      |
| ---------------------------- | ----- | ------------------------------------------------------ |
| Principal Architect          | 1     | Layer boundaries · import law · freeze compliance      |
| Principal Solution Architect | 1     | Multi-tenant · integration · export surfaces           |
| Security Architect           | 1     | Encryption · audit · fail-open CI · threat intel SLO   |
| Compliance / Audit           | 2     | GDPR · SOC2 mapping · suppression audit · residency    |
| Senior DevOps / SRE          | 2     | SLOs · OTel · SSE · fleet materialization · CI gates   |
| Backend engineers            | 6     | Projections · intelligence · BFF · storage · event bus |
| Frontend engineers           | 4     | VDS · 65 widgets · 9+ modes · a11y                     |
| Full-stack / integration     | 3     | MCP · IDE · PR surface · webhooks                      |
| QA / performance             | 2     | Architecture tests · SLO gates · adversarial suite     |
| Product / UX                 | 2     | Workflow moments · persona reviews · density/profile   |
| Technical writer             | 1     | `docs/slo.md` · VDS · runbooks                         |


**Decision protocol:** No sprint starts without exit gate sign-off from Principal Architect + domain owner (Security for Foundation P2–P3, Frontend lead for Face S5+).

---

## Architecture reference assets

All diagrams live in `docs/architecture/05-face(B)/`:


| Asset                      | File                                                                                                     | What it encodes                                                                                                                                                                                                                  |
| -------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Unified 10-layer stack** | [architecture.png](./architecture.png)                                                                   | Compute → Persistence → Workspace → Projection → **EngineeringProjection (SSOT)** → Platform Intelligence → Reasoning → Experience → Widget Platform → Adaptive Workspace; Event Bus + Cross-cutting foundations; Gen1–9 roadmap |
| **Face vs 2031 fork**      | [venruk_full_architecture_face_to_2031.png](./venruk_full_architecture_face_to_2031.png)                 | Shared foundation through EngineeringProjection; **TierFeatureGate** routes static (Face) vs adaptive (2031); 65 widgets unchanged                                                                                               |
| **Data & contract flow**   | [Dataflow_and_contract flow.png](./Dataflow_and_contract%20flow.png)                                     | Canonical objects → EngineeringProjection → **ScanReport v1 (public)** vs **ViewDTO (internal)**; ReportProfile redaction at generation time                                                                                     |
| **Event flow**             | [venruk_data_contract_event_flow.html](./venruk_data_contract_event_flow.html)                           | Triggers → Scan Engine / Continuous Scanner → SSE · fleet · notifications · PR · CVE alerts                                                                                                                                      |
| **Human control model**    | [Venruk 2031_automates_vs_what_humans_control.png](./Venruk%202031_automates_vs_what_humans_control.png) | Autonomous vs human-required actions; 6 safety guarantees; 10 capabilities; learning loop Gen5→Gen9                                                                                                                              |


**Core principles (from unified diagram):** Immutable truth · Evidence first · Projection is SSOT · Domain driven · Event driven · Extensible · Developer first · **AI augmented, never replacing engineering judgment**.

---

## Unified architecture — 10 layers

```mermaid
flowchart TB
    subgraph L1["L1 Compute — FROZEN"]
        CP[Scanners · Correlation · Governance · Review]
    end

    subgraph L2["L2 Persistence"]
        IS[IntelligenceSnapshot]
        EB[(Event Bus — Foundation+)]
    end

    subgraph L3["L3 Engineering Workspace — no UI"]
        WS[Canonical contexts only]
    end

    subgraph L4["L4 Projection Builder"]
        PB[Merge · Normalize · DTO graph]
    end

    subgraph L5["L5 Engineering Projection — SSOT HANDOFF"]
        EP[Immutable read model]
    end

    subgraph L6["L6 Platform Intelligence"]
        PI[Engineering · Security · Architecture · Delivery · +Memory · Org · Conversation · Prediction · Business · Threat]
    end

    subgraph L7["L7 Reasoning"]
        RL[Insight · Prediction · Decision · Recommendation · Explainability]
    end

    subgraph L8["L8 Experience"]
        EL[Experience · Personalization · Composition]
        TFG{TierFeatureGate}
    end

    subgraph L9["L9 Widget Platform"]
        WR[65 widgets · VDS · Registry]
    end

    subgraph L10["L10 Adaptive Workspace"]
        AW[Executive · Engineering · Security · +2031 modes]
    end

    subgraph contracts["Contract fork"]
        SR[ScanReport v1 public]
        VD[ViewDTO internal]
    end

    CP --> IS --> WS --> PB --> EP
    EP --> PI --> RL --> EL
    TFG -->|static| SC[StaticModeComposition]
    TFG -->|adaptive| AC[AdaptiveCompositionEngine]
    SC & AC --> WR --> AW
    EP --> SR
    SC & AC --> VD
    EB -.-> IS & AW
```



### Canonical vs derived (law)

```
PERSIST (canonical):     Scan · Snapshot · Workspace · Finding · Decision · Capability
NEVER persist as truth:  Health Score · Risk Score · AI Summary · Widgets · Recommendations · Rankings
DERIVE at read time:     EngineeringProjection → ScanReport / ViewDTO / widgets
```

### TierFeatureGate — static vs adaptive

```mermaid
flowchart LR
    EP[EngineeringProjection] --> TFG{TierFeatureGate}
    TFG -->|Community Free Pro Team| STATIC[StaticModeComposition]
    TFG -->|Business Enterprise| ADAPT[AdaptiveCompositionEngine]
    STATIC --> W65[65 Widget Registry — unchanged]
    ADAPT --> W65
    W65 --> REN[Rendering Engine — unchanged]
```




| Tier                          | Composition  | Platform Intelligence domains                                           |
| ----------------------------- | ------------ | ----------------------------------------------------------------------- |
| Community / Free / Pro / Team | **Static**   | engineering, security, architecture, delivery                           |
| Team+                         | Static       | + organization, memory                                                  |
| Business / Enterprise         | **Adaptive** | + conversation, prediction, business, threat (+ full set on Enterprise) |


---

## Comparison — three prior plans vs this mega plan

### Architecture advancement score (2031 lens)


| Criterion              | Freeze v3         | Cursor MASTER  | Sonnet B (3 sessions) | **Mega plan**           |
| ---------------------- | ----------------- | -------------- | --------------------- | ----------------------- |
| Spine / persistence    | ★★★★★ implemented | ★★★★☆          | ★★★★☆                 | ★★★★★ preserves v3      |
| Layer clarity          | ★★★☆☆             | ★★★★☆          | ★★★★★                 | ★★★★★                   |
| Dual contracts         | ★★★★☆             | ★★★☆☆          | ★★★★★                 | ★★★★★                   |
| Enterprise hardening   | ★★☆☆☆ deferred    | ★★★★☆          | ★★★★★                 | ★★★★★ Part 2            |
| Adaptive / 2031        | ★★☆☆☆ vision      | ★★★★☆          | ★★★★★                 | ★★★★★ Part 3            |
| Human control / safety | ★★☆☆☆             | ★★★☆☆          | ★★★★★                 | ★★★★★                   |
| Sprint realism         | N/A               | ★★★★★          | ★★☆☆☆                 | ★★★★★ merged            |
| **Overall**            | **Governance**    | **Operations** | **Architecture**      | **Execution authority** |


### Verdict

- **Freeze v3** — still **constitutional law**; P0 done; do not regress.  
- **Cursor MASTER** — best **operational** sequencing; superseded for execution order but kept as reference.  
- **Sonnet B** — best **architectural** model; pacing too aggressive alone.  
- **This mega plan** — **recommended execution authority**; merges all three under v3.

### Conflicts resolved (binding)


| Topic                       | Resolution                                                                                              |
| --------------------------- | ------------------------------------------------------------------------------------------------------- |
| Modes (Face)                | 9 static: engineering, executive, security, platform, fleet, repository, compliance, trends, benchmarks |
| AI / Insights / Agent modes | **2031 Part 3** + tier-gated sidebar                                                                    |
| Widget delivery             | 65 catalog; 4 batches; not one sprint                                                                   |
| Foundation timing           | **Parallel** with Face (backend-only; zero frontend conflict)                                           |
| Event bus                   | Foundation builds; Face only defines event type catalog                                                 |
| VDS                         | Face S1 starts; 2031 extends grammar (EvidenceBadge, TrustBadge)                                        |
| Finding fingerprint         | **2031 S2** — load-bearing for memory; Foundation stubs only                                            |
| Human merge on auto-fix     | **Always required** — non-negotiable (2031 control model)                                               |


---

# Part 1 — Venruk Face (Static Experience)

**Reference:** [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md) · Session 1 of 3  
**Outcome:** 65 React widgets · 10 static modes · `WorkspaceCompositionStrategy` · VDS · architecture CI  
**Does not touch:** Compute plane · ScanReport schema · existing BFF routes (add only with approval)

### Face — workflow moments (design north star)


| Moment           | Surface              | Primary need                        |
| ---------------- | -------------------- | ----------------------------------- |
| PR opened        | PR Markdown          | Delta + top 3 actions + fix command |
| Daily triage     | Engineering mode     | Decision queue + ownership gaps     |
| Security review  | Security mode        | Reachability with evidence grades   |
| Executive update | Executive mode       | Risk posture, zero CVE jargon       |
| CI gate          | SARIF / minimal JSON | Pass/fail + new findings            |
| Agent query      | MCP                  | Evidence-rich, no human formatting  |


### Face — Engineering Mode hero (frozen IA)

4-block hero: **Engineering Brief** · **Decision Queue + Risk Delta** · **Indicator Strip (4 named, no composite grade hero)**.

### Face sprints (S0–S10)


| Sprint  | Duration | Deliverables                                                                                                                   | Gate                                          |
| ------- | -------- | ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------- |
| **S0**  | 1 wk     | Plan lock · gap audit · team sign-off                                                                                          | Architect approval                            |
| **S1**  | 2 wk     | `platform/composition.py` protocol + StaticModeComposition · 9-mode registry · profile/density · VDS skeleton · TanStack Query | Navigate 9 skeleton modes                     |
| **S2**  | 1 wk     | Architecture CI (Python + frontend) · ScanReport determinism tests                                                             | CI fails on import violation                  |
| **S3**  | 2 wk     | `EngineeringProjection` dataclass · builder emits it · Platform Intelligence grouping                                          | Unit tests green                              |
| **S4**  | 2 wk     | PR surface verify (DiffEngine · 60KB · stable · top-3)                                                                         | PR demo                                       |
| **S5**  | 3 wk     | Engineering mode · 4-block hero · 8 widgets live                                                                               | Developer persona pass                        |
| **S6**  | 2 wk     | Executive + Security modes                                                                                                     | Exec no-jargon · security reachability grades |
| **S7**  | 3 wk     | Remaining 7 modes · widget batches B+C (~33 widgets)                                                                           | All modes routable                            |
| **S8**  | 2 wk     | Widget batch D · 65/65 registered · ≥90% live data                                                                             | Registry complete                             |
| **S9**  | 2 wk     | Decision Intelligence v1 · DecisionOption tradeoffs                                                                            | ≥2 options on real finding                    |
| **S10** | 2 wk     | Face RC · laws audit · WCAG 2.2 · Lighthouse · update ARB §17                                                                  | **Face RC — complete 2026-06-29**             |


**Face team allocation:** 4 frontend · 2 backend (projections/composition) · 1 QA · 1 architect · 1 product.

---

# Part 2 — Venruk Foundation (Platform Hardening)

**Reference:** [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md) · Session 2 of 3  
**Outcome:** Enterprise-grade platform beneath the workspace  
**Parallel rule:** Backend-only — **may run alongside Face S1–S8** without frontend conflicts  
**Does not touch:** Widget system · Next.js · compute plane · ScanReport v1 schema

### Foundation — cross-cutting concerns (from unified diagram)

Security & compliance · Observability · Multi-tenancy · Data residency · Reliability & scale · Performance · Extensibility.

### Foundation pillars


| Pillar            | Key deliverables                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------- |
| **SLOs as code**  | 12+ SLOs in `platform/slo.py` · OTel histograms · error budgets · CI validation                           |
| **Storage tiers** | Hot/Warm/Cold/Analytics · `StorageProvider` protocol · incremental `parent_snapshot_id` + `changed_paths` |
| **Enterprise**    | Auth scopes · per-tenant rate limits · RFC 9457 · audit trail · GDPR export/purge · fail-open CI          |
| **Encryption**    | AES-256-GCM · key hierarchy · break-glass · **data_residency hard fail**                                  |
| **Real-time**     | SSE scan + workspace events · scan management endpoints · stale data policy                               |
| **Fleet**         | Event-driven materialization · failure isolation · fan-out limits · portfolio summary p95 < 200ms         |
| **Notifications** | In-app · HMAC webhooks · triggers (scan, CVE, SLO breach, stale data)                                     |
| **Future hooks**  | Memory · business impact · forecasting · feedback · BriefProvider stubs                                   |


### Foundation sprints (FND1–FND6)


| Sprint   | Duration | Deliverables                                                                               | Gate                                      | Parallel with Face |
| -------- | -------- | ------------------------------------------------------------------------------------------ | ----------------------------------------- | ------------------ |
| **FND1** | 2 wk     | `slo.py` · `observability.py` · `docs/slo.md` · `@measure_slo` on critical paths · CI gate | 12+ SLOs validated in CI                  | S1–S2              |
| **FND2** | 3 wk     | Storage tiers · residency enforcement · encryption · incremental snapshot fields           | EU snapshot → non-EU store **hard fails** | S2–S4              |
| **FND3** | 3 wk     | Auth scopes · rate limits · audit trail · compliance export · GDPR · fail-open CI          | Every workspace access logged             | S4–S6              |
| **FND4** | 3 wk     | SSE endpoints · scan CRUD · stale policy · fleet materializer                              | Scan complete → SSE → fleet updated       | S5–S7              |
| **FND5** | 2 wk     | Notifications · webhooks · search · keyboard shortcuts spec                                | End-to-end notification demo              | S7–S8              |
| **FND6** | 2 wk     | Future hooks · performance gate tests · adversarial suite (quarterly job)                  | Performance gates green                   | S9–S10             |


**Foundation team allocation:** 4 backend · 2 DevOps/SRE · 1 security · 1 compliance · 1 architect.

### Foundation — event types (implement in FND4)

```
scan.started · scan.stage.completed · scan.completed · scan.failed
snapshot.persisted · workspace.invalidated · projection.rebuilt · pr.comment.posted
```

All events carry: `scan_id`, `repo_id`, `tenant_id`, `timestamp` — tenant isolation at bus level.

---

# Part 3 — Venruk 2031 (Adaptive Intelligence)

**Reference:** [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) · Session 3 of 3  
**Prerequisite:** Face RC (S10) **stable** · Foundation RC (FND6) **stable**  
**Changes only:** Experience layer · full Platform Intelligence · Reasoning additions · 10 capabilities  
**Unchanged:** 65 widgets · rendering engine · architecture law · EngineeringProjection handoff

### 2031 — human control model (from reference diagram)

**Venruk automates:** continuous watch · incremental scan · brief generation · CVE monitoring · fix generation · test validation · PR opening · fleet materialization · memory recall.

**Humans always control:** PR merge approval · policy activation · risk acceptance · FP marking · tier capability enable · AI rank override · break-glass · GDPR purge.

**Safety guarantees:** human merge gate · fix must pass tests · max 3 fix attempts · deterministic fallback · append-only audit · fail-open CI.

### 2031 — ten capabilities


| #   | Capability                                       | Primary layer         |
| --- | ------------------------------------------------ | --------------------- |
| 1   | Ambient continuous intelligence (`venruk watch`) | Compute + SSE patches |
| 2   | AI code provenance (TrustLevel badges)           | Platform Intelligence |
| 3   | Autonomous remediation (PR, never auto-merge)    | Reasoning + fixes     |
| 4   | Conversational intelligence (grounded Q&A)       | Platform Intelligence |
| 5   | Real-time threat intelligence (< 60s CVE SLO)    | Platform Intelligence |
| 6   | Engineering memory (pgvector + fingerprint)      | Platform Intelligence |
| 7   | Organizational intelligence (team-level only)    | Platform Intelligence |
| 8   | Natural language policy engine                   | Compute + Reasoning   |
| 9   | Business impact quantification (exposure not $)  | Platform Intelligence |
| 10  | Multi-model orchestration (ModelRouter)          | Cross-cutting         |


### 2031 — new modes (tier-gated)

Static 9 (all tiers) + **provenance · remediation · threats · memory · organization · policies · conversation** (tier-controlled). ConversationPanel overlay (press C) on all modes.

### 2031 sprints (Y31–Y37)


| Sprint  | Duration | Deliverables                                                                               | Gate                          |
| ------- | -------- | ------------------------------------------------------------------------------------------ | ----------------------------- |
| **Y31** | 2 wk     | `tier_gate.py` · TierFeatureGate on all BFF requests · composition routing                 | Business tier → adaptive path |
| **Y32** | 3 wk     | **FindingFingerprint** (load-bearing) · pgvector memory · Decision Queue memory enrichment | Rename file → same finding ID |
| **Y33** | 3 wk     | ExperienceEngine · PersonalizationEngine · AdaptiveCompositionEngine · VDS badges          | Intent changes widget set     |
| **Y34** | 3 wk     | Org · Prediction · Business · Threat intelligence domains + endpoints                      | Tier domain matrix enforced   |
| **Y35** | 2 wk     | Prediction · Decision Intelligence · Explainability engines · IntelligenceAugmentation     | Every AI claim has evidence   |
| **Y36** | 4 wk     | All 10 capabilities E2E · new BFF `/v1/api/`* · 2031 modes · `venruk watch`                | Per-capability demos          |
| **Y37** | 2 wk     | Architecture tests · 5-persona × all tiers review · **2031 RC**                            | **2031 RC**                   |


**2031 team allocation:** 6 backend · 2 frontend (modes/overlays only) · 2 ML/AI · 2 security · 1 compliance · 1 architect · 1 product.

---

## Unified program timeline

```mermaid
Unified program timeline
⚠️
Mermaid Syntax Error
gantt
    title Venruk Next-Gen Program (parallel Foundation)
    dateFormat YYYY-MM-DD
    section Face
    S0-S2 Foundation shell + Arch CI    :f1, 2026-07-01, 4w
    S3-S4 Projection + PR                 :f2, after f1, 4w
    S5-S8 Modes + Widgets                 :f3, after f2, 10w
    S9-S10 Decision + Face RC             :f4, after f3, 4w
    section Foundation
    FND1-FND2 SLO + Storage               :n1, 2026-07-01, 5w
    FND3-FND4 Enterprise + Realtime       :n2, after n1, 6w
    FND5-FND6 Notify + Polish              :n3, after n2, 4w
    section 2031
    Y31-Y37 Adaptive Intelligence         :y1, after f4, 19w
```




| Milestone                     | Target                | Criteria            |
| ----------------------------- | --------------------- | ------------------- |
| **Face RC**                   | ~Week 24              | S10 gate            |
| **Foundation RC**             | ~Week 22 *(parallel)* | FND6 gate           |
| **2031 RC**                   | ~Week 44              | Y37 gate            |
| Wave B / PQP product surfaces | After 2031 RC         | Explicitly deferred |


---

## Import law (CI-enforced — all parts)

```
compute      → nothing
persistence  → storage adapters only
intelligence → persistence read-only
contract     → intelligence + persistence read-only
projection   → intelligence only
experience   → projection only
surface      → projection OR contract only
```

React/MCP/CLI **never** import Python intelligence modules directly.

---

## Mapping — Cursor MASTER F0–F12 → Mega plan


| Cursor          | Mega                     |
| --------------- | ------------------------ |
| F0              | S0 + mega plan lock      |
| F1–F2           | S1 + S3 + FND1           |
| F3              | S8 (DTO registry spread) |
| F4              | S4                       |
| F5–F8           | S5–S8                    |
| F9              | S9                       |
| F10 Goal Engine | Y33–Y36 (2031)           |
| F11 Agent + IDE | Y36 + FND5               |
| F12             | S10 Face RC              |
| Foundation doc  | FND1–FND6                |
| 2031 docs       | Y31–Y37                  |


---

## Appendix — source document index


| Doc                                                                                       | Role                              |
| ----------------------------------------------------------------------------------------- | --------------------------------- |
| [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md)                | Constitutional law                |
| [MASTER_VENRUK_FACE_REDEMPTION_PLAN.md](../05-face/MASTER_VENRUK_FACE_REDEMPTION_PLAN.md) | Historical reference · gap matrix |
| [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md)                                            | Face session spec                 |
| [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md)                                | Foundation session spec           |
| [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md)                                            | 2031 session spec                 |
| [VENRUK_FACE_ARCHITECTURE2.md](./VENRUK_FACE_ARCHITECTURE2.md)                            | Layer text diagram                |
| [WIDGETS.md](./WIDGETS.md)                                                                | 65-widget catalog                 |
| [VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md](./VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md)          | Frontend scope · signed v1.2      |


---

## Sign-off checklist (planning only)

- [ ] Principal Architect — layer model + import law  
- [ ] Security Architect — Foundation P2–P3 + 2031 control model  
- [ ] Compliance — audit · residency · GDPR purge process  
- [ ] Principal Solution Architect — tier matrix + contract fork  
- [ ] Product — workflow moments + persona gates  
- [ ] DevOps — SLO table + parallel track feasibility  

**Next action:** Execute **Face S0** gap audit per [VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md](./VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md) §13 against `.venruk/store/snapshots/latest.json` and `dashboard/web/`.

---

*Planning document only. No implementation authorized until sign-off. Version nextgen-v2.0.0-mega.*