# ==============================================================================
# Engineering Knowledge Publishing Program (EKPP)
# Implementation Program — Product Strategy → Published Engineering Knowledge
# ==============================================================================

Version: 1.0

Status: Ready for Implementation

Owner: Venruk Product Board / Platform Engineering

Classification: Implementation Program (NOT architecture, NOT vision)

Consumes: VPAS (frozen) + `docs/PRODUCT_STRATEGY/03_ENGINEERING_KNOWLEDGE_PUBLISHING.md`

Primitives: `docs/PRODUCT_STRATEGY/08_PRODUCT_PRIMITIVES.md` (canonical)

==============================================================================

# 1. Purpose

Translate the Engineering Knowledge Publishing product strategy into an
implementation-ready engineering program.

Engineering Knowledge → Published Engineering Knowledge.

The program delivers Knowledge Objects, the Blueprint Engine, Engineering
Reports, Engineering Passport, Living Documentation, and the Publishing
Runtime — consuming existing VPAS services only.

==============================================================================

# 2. Vision

Every repository has a continuously updated engineering handbook. Every Pull
Request improves organizational knowledge. Documentation never goes stale
because it is derived, not written.

==============================================================================

# 3. Relationship to VPAS

VPAS is FROZEN. This program:

- introduces NO new architectural layers or ENG-* capabilities
- registers as a product capability in `venruk.product.registry`
- renders exclusively through the Presentation Platform (ENG-04xx)

Consumed VPAS capabilities:

| Layer | ENG-* | Service consumed |
|---|---|---|
| Platform Core | ENG-0003/0004/0005 | Workspace, Memory, Snapshot Store |
| Platform Core | ENG-0007 | Contract Plane DTO registration |
| Intelligence | ENG-0100 | IntelligenceBundle (`derive_intelligence`) |
| Intelligence | ENG-0101 | Repository Intelligence + DNA (`intelligence/repository/dna.py`) |
| Intelligence | ENG-0104/0103/0105/0106 | Architecture / Security / Quality / Delivery intelligence |
| Intelligence | KG (§34) | `intelligence.graph`, `knowledge_graph_query` |
| Reasoning | ENG-0201/0206/0209/0210 | Reasoning, decisions, recommendations, evidence |
| Experience | ENG-0304 | Personalization (audience adaptation) |
| Presentation | ENG-0400 | Presentation Coordinator (render seam) |
| Presentation | ENG-0406 | Export Engine (`venruk.reports.generator`) |
| Presentation | ENG-0413/0414 | SARIF, HTML/PDF renderers |
| Presentation | ENG-0415/0416 | Slack/Teams, Wallboard renderers |
| Engineering OS | ENG-0702/0703/0704 | Workflow, Scheduler, Job Engine (sync jobs) |
| Engineering OS | ENG-0714 | Feature Flags |
| Enterprise | ENG-0806/0807 | Compliance packages, Audit evidence |

==============================================================================

# 4. Relationship to Product Strategy

| Strategy element | Implemented as |
|---|---|
| Knowledge Objects | `KnowledgeObject` DTO + generator service |
| Blueprint Engine | `BlueprintEngine` composing Knowledge Objects |
| Engineering Reports | Report generators over IntelligenceBundle + reasoning |
| Architecture / CTO / Executive Reports | Named report templates |
| Engineering Passport / Repository DNA | Extends PC-01 `EngineeringIdentity` (NOT a duplicate) |
| Living Documentation | Sync runtime re-publishing on change events |
| Publishing Runtime + Export Pipeline | Publisher service → ENG-0406 Export Engine + renderers |
| Documentation Synchronization | Event-driven refresh via ENG-0006 + scheduler |

Product Primitives used verbatim: Knowledge Object, Blueprint, Engineering
Report, Engineering Passport, Engineering Memory, Learning Event.

==============================================================================

# 5. Runtime Architecture

```
Repository / scan complete / execution outcome / schedule
        │
        ▼
  Engineering Session (shared primitive, program 12 runtime reused)
        ▼
  Workspace + IntelligenceBundle        ← ENG-0003 / ENG-0100
        ▼
┌─ Knowledge Object Generator ───────────────────────────────┐
│  facts → KnowledgeObject[] (versioned, evidence-grounded)  │
└──────────────┬─────────────────────────────────────────────┘
               ▼
  Blueprint Engine            ← composes objects into Blueprints
               ▼
  Report Generators           ← Architecture / CTO / Executive / Debt / DD
               ▼
  Passport Service            ← PC-01 identity + DNA + timeline
               ▼
  Publishing Runtime          ← audience + target resolution
               ▼
  Export Pipeline             ← ENG-0406 + ENG-0413/0414/0415 renderers
               ▼
  Knowledge Repository        ← versioned store (.venruk/knowledge/ + optional git)
               ▼
  Documentation Sync          ← change events → re-publish stale objects
```

==============================================================================

# 6. Dependency Graph

```
ENG-0100 IntelligenceBundle ─┬─► KnowledgeObjectGenerator
Knowledge Graph ─────────────┤
ENG-0004 Memory ─────────────┤
PC-01 Identity/DNA ──────────┘
        │
        ▼
BlueprintEngine ─► ReportGenerators ─► PublishingRuntime ─► ExportPipeline
        │                                     │
        └────────► PassportService ───────────┘
                                              ▼
                                   ENG-0406/0413/0414 renderers
Program 12 (soft): execution outcomes enrich timeline objects
Program 14 (soft): wisdom/lessons become Knowledge Objects
```

Hard deps: VPAS Parts 02–06. Soft deps: Programs 12/14 enrich content but
are not required for first publish.

==============================================================================

# 7. Runtime Flow

1. Trigger: `venruk blueprint architecture`, `venruk report cto`,
   `venruk onboard`, scan-complete event, or scheduled sync.
2. Engineering Session opened (program 12 session runtime reused; kind =
   `blueprint_generation` / `report_generation` / `onboarding`).
3. Workspace + IntelligenceBundle derived (read-only).
4. Knowledge Object Generator emits typed objects (component, capability,
   decision, risk, debt, ownership, timeline entry, metric, evidence) —
   each with evidence refs, confidence, version, and source snapshot id.
5. Blueprint Engine selects a blueprint template (architecture, security,
   dependency, migration, …) and composes objects into a `Blueprint`.
6. Report Generators produce audience-specific `EngineeringReport`s
   (engineering / CTO / executive / investor), reusing PC-02
   `NarrativeEngine.executive_summary()` for narrative sections — never a
   second narrative path.
7. Passport Service assembles `EngineeringPassport` from PC-01 identity,
   DNA, topology, timeline, ownership, health, risk.
8. Publishing Runtime resolves targets (markdown, HTML, PDF, Slack, wiki)
   and invokes the Export Pipeline (ENG-0406 + renderers).
9. Artifacts + manifests written to the Knowledge Repository with content
   hashes; publication event emitted.
10. Documentation Sync subscribes to `scan.completed`,
    `execution.outcome.recorded`, `learning.lesson.recorded` and re-publishes
    only stale objects (hash diff).

==============================================================================

# 8. Module Responsibilities

| Module | Responsibility | Reuse or New |
|---|---|---|
| `knowledge_objects.py` | Generate + version Knowledge Objects | NEW (composes ENG-0100 outputs) |
| `blueprint_engine.py` | Compose Blueprints from objects | NEW (templates) |
| `reports.py` | Engineering/CTO/Executive/DD reports | REUSE `reports.generator`, PC-02 narrative; NEW templates |
| `passport.py` | Engineering Passport | REUSE PC-01 `identity/facade.py`; NEW assembly |
| `publishing.py` | Publishing Runtime + target resolution | NEW (thin) |
| `export.py` | Export Pipeline binding | REUSE ENG-0406 `reports/{generator,html,sarif}.py`, ENG-0415/0416 renderers |
| `sync.py` | Living Documentation refresh | NEW (event subscriber + ENG-0703 schedule) |
| `store.py` | Knowledge Repository (versioned artifacts) | NEW (JSONL manifest + files, pattern of existing stores) |
| `facade.py` | Product facade + registry entry | NEW |

==============================================================================

# 9. Repository Mapping (evidence — reuse before build)

| Existing module | Role in EKPP | Status today |
|---|---|---|
| `src/venruk/reports/generator.py` | Export Engine (ENG-0406) | partial |
| `src/venruk/reports/html.py` | HTML/PDF renderer (ENG-0414) | partial |
| `src/venruk/reports/sarif.py` | SARIF renderer (ENG-0413) | implemented |
| `src/venruk/presentation/renderers/slack_teams.py` | Slack/Teams target (ENG-0415) | partial |
| `src/venruk/presentation/renderers/wallboard.py` | Wallboard target (ENG-0416) | partial |
| `src/venruk/product/identity/facade.py` | Passport base (PC-01) | MVP |
| `src/venruk/intelligence/repository/dna.py` | Repository DNA | partial |
| `src/venruk/intelligence/dna_topology.py` | Topology objects | implemented |
| `src/venruk/product/voice/narrative_engine.py` | Executive narrative (PC-02) | MVP |
| `src/venruk/intelligence/graph.py` + `knowledge_graph_query.py` | KG objects | implemented |
| `src/venruk/projections/batch_a.py` (executive widgets) | Executive KPI source | implemented |
| `src/venruk/compliance/` | Compliance packages (ENG-0806) | partial |
| `src/venruk/platform/brief_scheduler.py` | Scheduled publish pattern | stub — extend, don't duplicate |
| `src/venruk/learning/timeline.py` | Timeline entries | partial |
| `image/new_version/*.mmd` + `DIAGRAM_STANDARDS.md` | Diagram objects for Architecture Blueprint | implemented |

Explicit non-duplicates:
- Passport EXTENDS PC-01 identity — no second identity model.
- Executive report REUSES PC-02 `executive_summary()` — no second narrative.
- Diagrams follow `docs/Venruk_VPAS/DIAGRAM_STANDARDS.md`.

==============================================================================

# 10. Required Reuse (mandatory)

1. All rendering/export flows through ENG-0406 Export Engine + ENG-041x
   renderers; no bespoke exporters.
2. PC-01 `EngineeringIdentity` is the passport core; passport adds fields
   via composition only.
3. PC-02 `NarrativeEngine` is the only prose/narrative generator
   (guardrailed); templates supply structure, not free text.
4. Evidence and confidence come from ENG-0210/GA-7E types.
5. Scheduling via ENG-0703/`brief_scheduler` pattern — no new scheduler.
6. Any LLM enrichment routes through ModelRouter (ENG-0111).

==============================================================================

# 11. New Modules (only where no equivalent exists)

| New module | Justification |
|---|---|
| `product/knowledge/knowledge_objects.py` | Knowledge Object primitive has no owner (audit: doc-only) |
| `product/knowledge/blueprint_engine.py` | Blueprint Engine absent (audit: DDE spec narratives only) |
| `product/knowledge/passport.py` | Engineering Passport genuinely missing (audit-confirmed) |
| `product/knowledge/publishing.py` + `sync.py` + `store.py` | Publishing/sync runtime absent |
| Onboarding template set | `venruk onboard` absent |

==============================================================================

# 12. Package Structure

```
src/venruk/product/knowledge/
    __init__.py
    facade.py               # KnowledgePublishingService
    models.py               # DTOs (below)
    knowledge_objects.py    # KnowledgeObjectGenerator
    blueprint_engine.py     # BlueprintEngine + templates/
    templates/              # blueprint + report templates (declarative)
    reports.py              # ReportGenerators
    passport.py             # PassportService
    publishing.py           # PublishingRuntime
    export.py               # ExportPipeline (ENG-0406 binding)
    sync.py                 # DocumentationSync
    store.py                # KnowledgeRepository

src/venruk/dashboard/routes/knowledge_routes.py   # /v1/api/product/knowledge/*
src/venruk/cli/commands/knowledge.py              # blueprint/report/passport/onboard
tests/unit/product/knowledge/
tests/architecture/test_knowledge_import_law.py
```

==============================================================================

# 13. API Contracts

| Method | Route | Purpose |
|---|---|---|
| POST | `/v1/api/product/knowledge/blueprints` | Generate blueprint `{kind}` |
| GET | `/v1/api/product/knowledge/blueprints/{id}` | Fetch blueprint + manifest |
| POST | `/v1/api/product/knowledge/reports` | Generate report `{kind, audience}` |
| GET | `/v1/api/product/knowledge/passport` | Engineering Passport |
| GET | `/v1/api/product/knowledge/objects` | Query Knowledge Objects (type, freshness) |
| POST | `/v1/api/product/knowledge/publish` | Publish artifact to target(s) |
| POST | `/v1/api/product/knowledge/sync` | Force documentation sync |
| GET | `/v1/api/product/knowledge/coverage` | Knowledge coverage + freshness metrics |

CLI: `venruk blueprint <kind>` · `venruk report <kind>` ·
`venruk passport` · `venruk onboard` · `venruk due-diligence` ·
`venruk knowledge sync`.

==============================================================================

# 14. Events

| Event | Payload core |
|---|---|
| `knowledge.object.created` | object_id, type, version, snapshot_id |
| `knowledge.object.stale` | object_id, reason (hash drift) |
| `knowledge.blueprint.published` | blueprint_id, kind, targets[], content_hash |
| `knowledge.report.published` | report_id, kind, audience, targets[] |
| `knowledge.passport.updated` | repo_id, version |
| `knowledge.sync.completed` | refreshed_n, stale_remaining |

Subscribed: `scan.completed`, `execution.outcome.recorded` (program 12),
`learning.lesson.recorded` (program 14).

==============================================================================

# 15. DTOs

```
KnowledgeObject           knowledge-object/1.0
  object_id, type, title, body{}, evidence_refs[], confidence,
  version, source_snapshot_id, content_hash, created_at, stale

Blueprint                 blueprint/1.0
  blueprint_id, kind, title, object_ids[], sections[], diagrams[],
  version, content_hash, generated_at

EngineeringReport         engineering-report/1.0
  report_id, kind, audience, sections[], narrative_refs[],
  metrics{}, version, generated_at

EngineeringPassport       engineering-passport/1.0
  repo_id, identity(PC-01 embed), dna{}, stack[], architecture{},
  capabilities[], timeline[], ownership{}, health{}, risk{}, version

PublicationManifest       publication-manifest/1.0
  artifact_id, artifact_kind, targets[], formats[], content_hash,
  published_at, publisher
```

All registered with Contract Plane descriptors; versions guarded by the
existing drift test.

==============================================================================

# 16. State Model

```
KnowledgeObject: fresh → stale → refreshed (new version) | retired
Blueprint/Report: draft → published → superseded
Passport: living (always latest version; history retained)
Sync job: scheduled → running → completed | partial(stale_remaining>0)
```

==============================================================================

# 17. Engineering Session Flow

Publishing runs inside an Engineering Session (program 12 runtime):
session kind `blueprint_generation` / `report_generation` / `onboarding`;
workspace snapshot pinned so every Knowledge Object is traceable to an
immutable snapshot; session close records a `published` outcome (feeds
Program 14 as a learning source: "Blueprint Updates", "Knowledge
Publications").

==============================================================================

# 18. Failure Handling

| Failure | Handling |
|---|---|
| Intelligence derivation fails | Session failed; nothing published |
| Template missing/invalid | Report skipped, others proceed; event with reason |
| Renderer/export failure | Retry once per target; partial manifest records failed targets |
| Narrative guardrail rejection (PC-02) | Section falls back to deterministic table; flagged in manifest |
| Sync storm (many stale) | Batch with scheduler backpressure (ENG-0703) |
| Store write failure | Publication aborted atomically; no partial manifest |

Published artifacts are immutable; corrections publish a new version.

==============================================================================

# 19. Observability

- `knowledge_stage_*` structured logs per pipeline stage.
- Coverage metrics: objects by type, freshness %, publish latency,
  sync lag — exposed via `/coverage` and SLO monitor (ENG-0112).
- Audit: every publication → ENG-0807 record (who, what, targets).

==============================================================================

# 20. Security

- Publishing targets validated against org allowlist (ENG-0805 policy).
- No secrets ever enter Knowledge Objects (guardrail scan on body).
- External targets (Confluence/Notion/Slack) use ENG-0716 API-gateway
  credential handling; tokens never stored in manifests.
- Investor/DD reports gated by tier (TierFeatureGate) + RBAC (ENG-0804).

==============================================================================

# 21. Configuration

```yaml
product:
  knowledge:
    default_targets: [markdown, html]
    knowledge_repository: .venruk/knowledge
    sync_schedule: "0 6 * * *"
    stale_threshold_days: 7
    blueprint_kinds: [architecture, security, dependency, deployment, migration]
```

==============================================================================

# 22. Feature Flags

| Flag | Gates |
|---|---|
| `product.knowledge` | Whole program |
| `product.knowledge.sync` | Living documentation auto-refresh |
| `product.knowledge.external_targets` | Confluence/Notion/Slack publishing |
| `product.knowledge.due_diligence` | Investor/DD report pack |

==============================================================================

# 23. Testing Strategy

| Layer | Tests |
|---|---|
| Unit | Object generator determinism, template rendering, hash/version logic |
| Contract | DTO versions in contract-plane drift guard |
| Integration | Fixture repo → architecture blueprint → HTML/MD artifacts diffed against golden files |
| Architecture | Import law; PC-01/PC-02 reuse asserted (no duplicate identity/narrative classes) |
| Freshness | Simulated change → sync marks stale → republish only stale |
| Dogfood | `venruk blueprint architecture` on venruk repo in CI; artifact archived |

Gates: `test_knowledge_phase_k<N>_green.py`.

==============================================================================

# 24. Migration Strategy

1. Existing `venruk report`-style outputs (`reports/generator.py` consumers)
   keep working; EKPP adds kinds rather than replacing.
2. `docs/engineering/dashboard.*` generation may later adopt the Publishing
   Runtime (optional, separate decision — no forced migration).
3. PC-01 share-card and identity APIs unchanged; passport is additive.
4. No data migration; knowledge repository is a new additive store.

==============================================================================

# 25. Implementation Phases

| Phase | Name | Content |
|---|---|---|
| K1 | Knowledge Objects | models, generator, store, facade, flags |
| K2 | Blueprint Engine | templates + architecture/security/dependency blueprints |
| K3 | Reports | engineering, CTO, executive, technical-debt reports |
| K4 | Passport + DNA | passport service, timeline integration |
| K5 | Publishing + Export | targets, manifests, ENG-0406 binding — **first GA** |
| K6 | Living Docs | sync runtime, staleness, schedules |
| K7 | Extended packs | onboarding, due-diligence, compliance packages |

==============================================================================

# 26. Sprint Plan

| Sprint | Phases | Exit gate |
|---|---|---|
| KP-1 | K1 | `_k1_green` (objects versioned + evidence-grounded) |
| KP-2 | K2 | `_k2_green` (architecture blueprint golden-file) |
| KP-3 | K3 + K4 | `_k3/_k4_green` (CTO report + passport) |
| KP-4 | K5 | `_k5_green` — **release: Blueprints & Reports** |
| KP-5 | K6 | `_k6_green` (sync only refreshes stale) |
| KP-6 | K7 + hardening | `_k7_green`, coverage dashboards, sign-off |

==============================================================================

# 27. Acceptance Criteria

- [ ] Knowledge Objects versioned, traceable to snapshot, evidence-grounded
- [ ] Blueprint Engine composes ≥3 blueprint kinds from objects only
- [ ] CTO + Executive reports reuse PC-02 narrative path (asserted)
- [ ] Passport embeds PC-01 identity (no duplicate model — asserted)
- [ ] All exports through ENG-0406/renderers (asserted)
- [ ] Sync republishes only stale objects (hash-diff test)
- [ ] Zero new ENG-*; VPAS untouched; import law green
- [ ] Full test gate green; dogfood blueprint archived in CI

==============================================================================

# 28. Exit Criteria

Program complete when: K1–K7 shipped behind flags, venruk repo dogfoods its
own architecture blueprint + CTO report weekly, documentation freshness ≥95%
on dogfood repo, and `KNOWLEDGE_PROGRAM_SIGNOFF.md` published.

==============================================================================

# 29. Success Metrics

Blueprint accuracy · Documentation coverage · Knowledge freshness % ·
Report quality (review score) · Documentation automation rate ·
Onboarding time reduction · Audit preparation time · Publish latency ·
Executive satisfaction.

==============================================================================

# Final Validation

✓ VPAS unchanged — presentation/export consumed, never modified
✓ Product Strategy preserved — pipeline §140–180 implemented 1:1
✓ Repository modules reused — reports/, renderers, PC-01, PC-02, KG, DNA (§9)
✓ ENG-* reuse — ENG-0406/0413/0414/0415 + intelligence stack, none created
✓ No duplicate runtimes — single narrative, single identity, single exporter (§10)
✓ Build order respected — Knowledge Publishing depends on VPAS only (hard)
✓ Product Primitives used verbatim
✓ Gen10 NOT implemented — publishes knowledge that Knowledge Commons will later consume

==============================================================================

END
