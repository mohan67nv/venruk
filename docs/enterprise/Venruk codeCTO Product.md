# Venruk / codeCTO — Product Architecture Map

Read-only exploration of `/home/mnvgowda/MNVProjects/codeCTO`. This report maps the intended multi-generation architecture and notes where implementation is complete vs. in progress.

---

## 1. Top-Level Package Tree (key files only)

```
src/venruk/
├── __init__.py              # __version__, __app_name__
├── __main__.py              # → cli.app.main
│
├── platform/                  # Platform Core v1 (FROZEN contracts)
│   └── __init__.py            # PlatformArtifact, PlatformResult, generate_id(), PlatformScope, …
│
├── core/                      # Scan domain models, config, cache, orchestrator wrapper
│   ├── models.py              # ScanResult, Finding, Severity, …
│   ├── orchestrator.py        # Thin wrapper → ScanService
│   └── cache.py               # Legacy cache.json
│
├── app/
│   └── scan_service.py        # Application scan entry (ScanPipeline coordinator)
│
├── pipeline/
│   ├── pipeline.py            # ScanPipeline
│   └── context.py             # PipelineContext (shared mutable state)
│
├── stages/                    # Pipeline stages
│   ├── discovery.py, scanning.py, correlation.py
│   ├── graph.py, enrichment.py, risk.py
│   └── __init__.py
│
├── scanners/, parsers/, scoring/, reports/, fixes/, ai/, plugins/
│
├── store/                     # GA-4 Intelligence Store (persistence abstraction)
│   ├── _base.py               # IntelligenceStore ABC
│   ├── _filesystem.py         # FilesystemStore → .venruk/store/
│   ├── _factory.py            # StoreFactory
│   ├── _discovery.py          # discover_store, create_store, get_or_create_store
│   ├── _writer.py, _reader.py, _managers.py, _models.py
│   └── __init__.py
│
├── intelligence/              # Gen1 + pipeline-time analysis
│   ├── context/               # GA-4C read boundary
│   │   ├── _context.py        # IntelligenceContext
│   │   └── _provider.py       # IntelligenceContextProvider
│   ├── query/                 # GA-4D RepositoryQueryEngine
│   ├── repository/            # GA-5A/5B/5C repo intelligence + capabilities
│   ├── knowledge/             # GA-5D KnowledgeEngine
│   ├── reasoning/             # GA-6A ReasoningEngine
│   ├── correlation/           # GA-6B CorrelationEngine
│   ├── evolution/             # GA-6C EvolutionEngine
│   ├── memory/                # GA-7B RepositoryMemory
│   ├── capabilities/          # GA-7C RepositoryCapabilityEngine
│   ├── platform/              # GA-7A orchestrator + GA-7D unified API
│   │   ├── orchestrator.py    # EngineeringIntelligenceOrchestrator
│   │   └── platform.py        # EngineeringIntelligencePlatform ★ Gen1 entry
│   ├── explainability/        # GA-7E ExplainabilityEngine
│   ├── impact/                # GA-7F ImpactPlatform
│   └── [pipeline modules]     # graph.py, reachability_analyzer.py, callsite_collector.py,
│                              # ownership.py, risk_attribution.py, tech_debt.py, …
│
├── fabric/                    # Gen2 — Engineering Intelligence Fabric
│   ├── __init__.py            # MemoryProvider, FabricConfig, skeleton contracts
│   ├── fabric.py              # EngineeringIntelligenceFabric ★ Gen2 entry
│   ├── registry.py            # RepositoryRegistry
│   ├── descriptor.py          # RepositoryDescriptor
│   ├── organization.py        # OrganizationMemory
│   ├── knowledge_engine.py    # KnowledgeFederationEngine
│   ├── knowledge.py           # OrganizationEntity, KnowledgeFederationResult
│   ├── reasoning_engine.py    # OrganizationReasoningEngine
│   ├── reasoning.py           # OrganizationDecision, OrganizationRecommendation
│   ├── health.py, portfolio.py, risk.py, search.py, completion.py
│   └── federation.py
│
├── learning/                  # Gen3 — Engineering Learning Platform
│   ├── fabric.py              # LearningFabric ★ Gen3 entry
│   ├── snapshot.py            # SnapshotStore, OrganizationSnapshot, LearningRegistry
│   ├── timeline.py            # Timeline, TimelineIndex, TimelineEvent
│   ├── engines.py             # TrendEngine, PatternEngine, EvolutionEngine, OutcomeEngine, …
│   ├── feedback.py, evidence.py, policy.py, session.py
│   └── __init__.py
│
├── cli/                       # Typer CLI (scan, attack-path, dashboard, …)
├── dashboard/, integrations/
```

---

## 2. Layer Diagram

```mermaid
flowchart TB
    subgraph L0["Layer -1: Platform Core (venruk.platform)"]
        PC[PlatformResult / PlatformProvenance / generate_id / PlatformScope]
    end

    subgraph LScan["Scan Execution (write path — runtime)"]
        CLI[CLI: venruk scan]
        ORCH[core.Orchestrator]
        SS[app.ScanService]
        PL[ScanPipeline]
        ST[Stages: Discovery→Scanner→Correlation→Graph→Enrichment→Risk]
        SR[ScanResult + metadata]
    end

    subgraph LStore["Persistence (GA-4)"]
        SF[StoreFactory]
        FS[FilesystemStore .venruk/store/]
        ICP[IntelligenceContextProvider]
        IC[IntelligenceContext]
    end

    subgraph LGen1["Generation 1 — Repository Intelligence"]
        RQE[RepositoryQueryEngine GA-4D]
        RIE[RepositoryIntelligenceEngine GA-5A]
        KE[KnowledgeEngine GA-5D]
        RE[ReasoningEngine GA-6A]
        CE[CorrelationEngine GA-6B]
        EE[EvolutionEngine GA-6C]
        ORC[EngineeringIntelligenceOrchestrator GA-7A]
        EIP[EngineeringIntelligencePlatform GA-7D ★]
        RM[RepositoryMemory GA-7B]
        CAP[RepositoryCapabilityEngine GA-7C]
        EXP[ExplainabilityEngine GA-7E]
        IMP[ImpactPlatform GA-7F]
    end

    subgraph LGen2["Generation 2 — Organization Fabric"]
        EIF[EngineeringIntelligenceFabric ★]
        RR[RepositoryRegistry]
        OM[OrganizationMemory]
        KFE[KnowledgeFederationEngine]
        ORE[OrganizationReasoningEngine]
        OHE[OrganizationHealthEngine / Portfolio / Risk / Search]
    end

    subgraph LGen3["Generation 3 — Learning Fabric"]
        LF[LearningFabric ★]
        SNAP[SnapshotStore / LearningRegistry]
        TL[TimelineIndex]
        ENG[Trend / Pattern / Evolution / Outcome / HistoricalSearch engines]
    end

    PC --> LGen1 & LGen2 & LGen3
    CLI --> ORCH --> SS --> PL --> ST --> SR
    SR -.->|intended| FS
    FS --> ICP --> IC
    IC --> RQE --> RIE --> KE --> RE --> CE --> EE
    ORC --> EIP
    EIP --> RM & CAP & EXP & IMP
    RM --> EIF
    RR --> EIF
    OM --> EIF
    EIF --> KFE & ORE & OHE
    EIF --> LF
    LF --> SNAP & TL & ENG
```

**Text stack (generations):**

```
Gen4 (planned)  AI Copilot — consumes Gen1/2/3, read-only
Gen3 (GA-9)     LearningFabric — snapshots + timeline + learning engines
Gen2 (GA-8)     EngineeringIntelligenceFabric — org federation
Gen1 (GA-7)     EngineeringIntelligencePlatform — per-repo unified API
GA-4            Intelligence Store + IntelligenceContext (read/write boundary)
Scan pipeline   Stages produce ScanResult + graph metadata
Platform Core   Shared immutable contracts (frozen)
```

---

## 3. Data Flow: Scan → Store → Query → Engines → Platform APIs

### 3.1 Scan execution (write plane — today)

```
venruk scan
  → core.Orchestrator.run()
  → app.ScanService.scan()
  → ScanPipeline([
       DiscoveryStage → ScannerStage → CorrelationStage →
       GraphStage → EnrichmentStage → RiskStage
     ])
  → Post-pipeline (still in ScanService):
       TechDebtPredictor, OwnershipEngine (tech-debt delta),
       RiskAttributionEngine, metadata assembly (attack_paths, reachability, pipeline diagnostics)
  → scoring.engine.calculate_scores()
  → ScanResult (findings, scores, metadata)
```

**Pipeline-time intelligence modules** (not Gen1 engines; run during scan):

| Module | Role | Consumes | Produces |
|--------|------|----------|----------|
| `stages/graph.py` | AST + KnowledgeGraph | source files | `context.graph`, call-site report |
| `intelligence/reachability_analyzer.py` | Reachability | graph, entrypoints | reachability report |
| `intelligence/attack_path_builder.py` | Attack paths | graph, findings | attack paths |
| `intelligence/ownership.py` | Owner enrichment | git, findings | finding.owner |
| `intelligence/risk_attribution.py` | Risk by owner | graph, findings | risk attribution |
| `intelligence/tech_debt.py` | Tech debt | graph | arch findings |

### 3.2 Persistence (Intelligence Store — infrastructure ready)

**Designed flow (GA-4):**

```
ScanResult
  → IntelligenceStore.save_scan()     # FilesystemStore → .venruk/store/scans/<id>.json
  → index.json + latest pointer updated atomically
```

**Read flow (implemented for consumers like `attack-path`):**

```
StoreFactory.resolve(project_root)
  → IntelligenceContextProvider.load_latest() | load_by_id(scan_id)
  → IntelligenceContext (immutable: ScanResult, attack_paths_block, scan_manifest)
```

**Important gap:** `save_scan()` is implemented in `store/_filesystem.py` and tested, but **no production CLI path calls it yet** — `venruk scan` returns `ScanResult` without persisting to the Intelligence Store. Legacy `.venruk/cache.json` still exists (`core/cache.py`, dashboard). GA-4 docs describe wiring `ScanService` → store as the target write path.

### 3.3 Gen1 analytical pipeline (read plane — on IntelligenceContext)

```
IntelligenceContext
  → RepositoryQueryEngine (indexes findings, reachability, risk — no re-scan)
  → RepositoryKnowledge + RepositoryIntelligenceEngine (GA-5A capabilities: DNA, patterns)
  → KnowledgeEngine.build_context() → EngineeringKnowledgeContext
  → ReasoningEngine.reason() → decisions, insights
  → CorrelationEngine.correlate() → initiatives, root causes
  → EvolutionEngine.analyze() → repository evolution (multi-scan)
```

Orchestrated by:

- **GA-7A** `EngineeringIntelligenceOrchestrator` — lazy, cached engine chain
- **GA-7D** `EngineeringIntelligencePlatform` — **canonical Gen1 public API** wrapping orchestrator + memory + capabilities + explainability + impact

### 3.4 Memory accumulation (Gen1 institutional memory)

```
EngineeringIntelligencePlatform.analyze()
  → orchestrator outputs (knowledge, reasoning, correlation, evolution, DNA)
  → RepositoryMemory.merge_scan(scan_id, knowledge_context, dna, reasoning_result, correlation_result)
  → PersistentSemanticGraph + SemanticIndex (append-only)
  → RepositoryCapabilityEngine.analyze(memory) → capabilities, duplicates, recommendations
```

### 3.5 Gen2 federation

```
EngineeringIntelligenceFabric
  → register_repository(RepositoryDescriptor)
  → notify_scan_complete(repo_id, scan_id, memory=RepositoryMemory)  # ingest hook
  → OrganizationMemory.ingest_scan() — federated view, no graph duplication
  → organization_knowledge() → KnowledgeFederationEngine.federate(repo_memories)
  → organization_reasoning() → OrganizationReasoningEngine
  → organization_health_report() / organization_portfolio() / organization_risks() / organization_search()
```

### 3.6 Gen3 learning

```
LearningFabric.snapshot_now(gen2_fabric)
  → calls Gen2 APIs (health, knowledge, reasoning, risks)
  → OrganizationSnapshot.capture() → LearningRegistry.record()
  → TimelineIndex.add(SNAPSHOT event)
  → patterns() / trends() / evolution() / historical_search() over snapshot history
  → feedback() on Gen2 recommendations
```

---

## 4. Generation Relationships

| Generation | Question answered | Entry point | Scope | Consumes | Never modifies |
|------------|-------------------|-------------|-------|----------|----------------|
| **Platform Core** | Shared contracts | `venruk.platform` | All | — | — |
| **Gen1 (GA-4–7)** | "What is true about **this repo**?" | `EngineeringIntelligencePlatform` | `REPOSITORY` | `IntelligenceContext`, prior `RepositoryMemory` | Store artifacts (read-only via provider) |
| **Gen2 (GA-8)** | "What is true about the **organization**?" | `venruk.fabric.fabric.EngineeringIntelligenceFabric` | `ORGANIZATION` | Multiple `RepositoryMemory`, registry | Gen1 per-repo memory (authoritative) |
| **Gen3 (GA-9)** | "What **changed** and what should happen next?" | `LearningFabric` | `ORGANIZATION` (snapshots) | Gen2 fabric outputs | Gen1, Gen2 |
| **Gen4 (GA-10, planned)** | Natural-language interface | Copilot kernel (blueprint only) | All | Gen1/2/3 | All intelligence layers |

**Dependency rule (from blueprints):** Each generation consumes outputs from the layer below and adds a new scope or time dimension. Gen3 is append-only snapshot history; Gen2 is federated views; Gen1 is point-in-time repo analysis.

---

## 5. Major Modules — Classes, Imports, Consumers, Data Direction

### Platform Core — `/home/mnvgowda/MNVProjects/codeCTO/src/venruk/platform/__init__.py`

| | |
|---|---|
| **Main types** | `PlatformArtifact`, `PlatformResult`, `PlatformMetrics`, `PlatformDiagnostics`, `PlatformVersion`, `PlatformProvenance`, `PlatformScope`, `generate_id()`, `Clock`, `PlatformTimer` |
| **Imports** | stdlib only (no intelligence deps) |
| **Consumed by** | All Gen1/2/3 engines, fabric descriptors, learning snapshots |
| **Data flow** | Outward — base contracts inherited by every engine result |

---

### Intelligence Store — `venruk/store/`

| | |
|---|---|
| **Main types** | `IntelligenceStore`, `FilesystemStore`, `StoreFactory`, `ScanManifest`, `StoreWriter`, `StoreReader` |
| **Imports** | `core.models.ScanResult` |
| **Consumed by** | `IntelligenceContextProvider`, tests; intended: scan write path, dashboard, API |
| **Data flow** | **In:** `ScanResult` via `save_scan()` · **Out:** deserialized scans via `load_scan()` |

---

### Intelligence Context — `venruk/intelligence/context/`

| | |
|---|---|
| **Main types** | `IntelligenceContext`, `IntelligenceContextProvider`, `ContextLoadResult` |
| **Imports** | `IntelligenceStore`, `attack_path_loader`, `ScanResult` |
| **Consumed by** | `RepositoryQueryEngine`, `EngineeringIntelligenceOrchestrator`, CLI (`attack-path`), `OrchestratorProvider` |
| **Data flow** | Store → Context (immutable read model) |

---

### Query — `venruk/intelligence/query/`

| | |
|---|---|
| **Main types** | `RepositoryQueryEngine`, filters, DTOs (`FindingResult`, `ScanSummary`, …) |
| **Imports** | `IntelligenceContext` |
| **Consumed by** | Orchestrator (first engine in chain), direct CLI/API consumers |
| **Data flow** | Context → indexed queries (findings, severity, risk, reachability) |

---

### Repository Intelligence — `venruk/intelligence/repository/`

| | |
|---|---|
| **Main types** | `RepositoryIntelligenceEngine`, `RepositoryCapability`, `RepositoryDNA`, `CapabilityRegistry` |
| **Imports** | `RepositoryKnowledge` (wraps context + query engine) |
| **Consumed by** | Orchestrator → KnowledgeEngine |
| **Data flow** | Context → observations/patterns/DNA |

---

### Knowledge — `venruk/intelligence/knowledge/`

| | |
|---|---|
| **Main types** | `KnowledgeEngine`, `KnowledgeRegistry`, `KnowledgeGraph`, `EngineeringKnowledgeContext` |
| **Imports** | Entity/relationship/observation models |
| **Consumed by** | Orchestrator, `RepositoryMemory.merge_scan()`, Gen2 federation (via memory nodes) |
| **Data flow** | Repo intelligence + registry → unified knowledge context |

---

### Reasoning — `venruk/intelligence/reasoning/`

| | |
|---|---|
| **Main types** | `ReasoningEngine`, `EngineeringDecision`, `EngineeringInsight`, `ReasoningResult` |
| **Imports** | `EngineeringKnowledgeContext`, deterministic rules |
| **Consumed by** | Orchestrator, Platform API, CorrelationEngine, Explainability, Gen2 org reasoning (analog) |
| **Data flow** | Knowledge → decisions/insights |

---

### Correlation — `venruk/intelligence/correlation/`

| | |
|---|---|
| **Main types** | `CorrelationEngine`, `EngineeringInitiative`, `RootCause`, `CorrelationResult` |
| **Imports** | Reasoning decisions + knowledge |
| **Consumed by** | Orchestrator, Platform, memory merge, Impact |
| **Data flow** | Reasoning + knowledge → initiatives/root causes |

---

### Evolution — `venruk/intelligence/evolution/`

| | |
|---|---|
| **Main types** | `EvolutionEngine`, `EvolutionSnapshot`, `RepositoryEvolution`, `snapshot_from_platform()` |
| **Imports** | Platform outputs across scans |
| **Consumed by** | Orchestrator, Platform; conceptually related to Gen3 `EvolutionEngine` (separate impl) |
| **Data flow** | Multi-scan snapshots → trends/deltas |

---

### Memory — `venruk/intelligence/memory/`

| | |
|---|---|
| **Main types** | `RepositoryMemory`, `PersistentSemanticGraph`, `SemanticIndex`, `InMemoryStore` |
| **Imports** | Knowledge/reasoning/correlation outputs |
| **Consumed by** | `EngineeringIntelligencePlatform`, `RepositoryCapabilityEngine`, Gen2 `OrganizationMemory`, `notify_scan_complete()` |
| **Data flow** | **In:** `merge_scan()` · **Out:** entity queries, similarity, knowledge reuse |

---

### Capabilities — `venruk/intelligence/capabilities/`

| | |
|---|---|
| **Main types** | `RepositoryCapabilityEngine`, `CapabilityCatalog`, `DuplicateCapabilityDetector`, `RepositorySearchEngine` |
| **Imports** | `RepositoryMemory` |
| **Consumed by** | Platform API (`capabilities()`, `search()`, `similar_capabilities()`) |
| **Data flow** | Memory → capability catalog, duplicates, recommendations |

---

### Platform (Gen1 API) — `venruk/intelligence/platform/`

| | |
|---|---|
| **Main types** | `EngineeringIntelligencePlatform`, `EngineeringIntelligenceOrchestrator`, `PlatformConfig`, `PlatformResult` |
| **Imports** | All Gen1 engines + context + memory |
| **Consumed by** | CLI (simulate, copilot context), tests, future Gen4 copilot |
| **Data flow** | Context + optional memory → unified `analyze()` result |

---

### Explainability — `venruk/intelligence/explainability/`

| | |
|---|---|
| **Main types** | `ExplainabilityEngine`, `EvidenceGraph`, `ExplanationEngine`, `RootCauseTracer` |
| **Imports** | Platform results, memory nodes |
| **Consumed by** | `EngineeringIntelligencePlatform.explain()`, `why()`, `evidence()` |
| **Data flow** | Entity/decision → explainability records |

---

### Impact — `venruk/intelligence/impact/`

| | |
|---|---|
| **Main types** | `ImpactPlatform`, `ImpactEngine`, `SimulationEngine`, `BlastRadius` |
| **Imports** | Memory graph, capability catalog, platform result |
| **Consumed by** | Platform `impact()`, `simulate_change()`, CLI simulate |
| **Data flow** | Entity + graph → blast radius / what-if simulation |

---

### Fabric (Gen2) — `venruk/fabric/`

| Module | Main class | Consumes | Consumed by |
|--------|-----------|----------|-------------|
| `fabric.py` | `EngineeringIntelligenceFabric` | `OrganizationMemory`, `RepositoryRegistry` | Gen3 `LearningFabric`, org dashboards |
| `registry.py` | `RepositoryRegistry` | `RepositoryDescriptor` | Fabric |
| `organization.py` | `OrganizationMemory` | `RepositoryMemory` refs | Fabric, federation |
| `knowledge_engine.py` | `KnowledgeFederationEngine` | dict of `RepositoryMemory` | `organization_knowledge()` |
| `reasoning_engine.py` | `OrganizationReasoningEngine` | `KnowledgeFederationResult` | `organization_reasoning()` |
| `health.py` | `OrganizationHealthEngine` | registry + federation + reasoning | `organization_health_report()` |
| `portfolio.py` | `EngineeringPortfolioEngine` | registry + knowledge | `organization_portfolio()` |
| `risk.py` | `OrganizationRiskEngine` | reasoning + knowledge | `organization_risks()` |
| `search.py` | `OrganizationSearchEngine` | registry + federation + reasoning | `organization_search()` |
| `completion.py` | Report types, `CapabilityExplorer` | Gen2 outputs | `organization_reports()` |

**Note:** `fabric/__init__.py` holds skeleton contracts + a stub `EngineeringIntelligenceFabric`. The **full implementation** is in `fabric/fabric.py`; tests import `from venruk.fabric.fabric import EngineeringIntelligenceFabric`.

---

### Learning (Gen3) — `venruk/learning/`

| Module | Main class | Consumes | Consumed by |
|--------|-----------|----------|-------------|
| `fabric.py` | `LearningFabric` | Gen2 `EngineeringIntelligenceFabric` | Future copilot, dashboards |
| `snapshot.py` | `LearningRegistry`, `OrganizationSnapshot`, `SnapshotStore` | Gen2 API outputs (serialized) | All learning engines |
| `timeline.py` | `TimelineIndex`, `TimelineEvent` | Snapshot events | `timeline()` |
| `engines.py` | `TrendEngine`, `PatternEngine`, `EvolutionEngine`, `OutcomeEngine`, `HistoricalSearchEngine` | Snapshot sequences | `trends()`, `patterns()`, etc. |
| `feedback.py` | `RecommendationFeedbackEngine` | User feedback on Gen2 recs | `feedback()`, `adjusted_recommendation()` |

---

## 6. Key Entry Points & Public APIs

| Entry point | Path | Purpose |
|-------------|------|---------|
| CLI | `venruk.cli.app:main` | User-facing commands |
| Scan | `core.Orchestrator` → `app.ScanService` | Run full scan pipeline |
| Store open | `store.StoreFactory.resolve()` / `get_or_create_store()` | Backend-agnostic store |
| Read intelligence | `intelligence.context.IntelligenceContextProvider` | Load scan without re-scanning |
| Query | `intelligence.query.RepositoryQueryEngine` | Findings/risk/reachability queries |
| Gen1 unified API | `intelligence.platform.EngineeringIntelligencePlatform` | **Single repo consumer entry** |
| Gen1 orchestrator (legacy) | `intelligence.platform.EngineeringIntelligenceOrchestrator` | Backward-compatible GA-7A |
| Gen2 org API | `fabric.fabric.EngineeringIntelligenceFabric` | **Organization consumer entry** |
| Gen3 learning API | `learning.fabric.LearningFabric` | **Historical learning entry** |
| Platform contracts | `venruk.platform` | All engine authors inherit from here |

**Recommended consumer patterns (from `__init__.py` docstrings):**

```python
# Gen1
from venruk.intelligence.platform import EngineeringIntelligencePlatform, PlatformConfig
platform = EngineeringIntelligencePlatform(context=ctx)
result = platform.analyze()

# Gen2
from venruk.fabric.fabric import EngineeringIntelligenceFabric
fabric = EngineeringIntelligenceFabric()
fabric.notify_scan_complete(repo_id, scan_id, memory=repo_memory)

# Gen3
from venruk.learning import LearningFabric
lf = LearningFabric()
ref = lf.snapshot_now(fabric)
```

---

## 7. Key File-to-File Connections

```
scan_service.py
  → pipeline/pipeline.py → stages/*.py
  → intelligence/{graph,reachability,ownership,risk_attribution,tech_debt}.py
  → scoring/engine.py → core/models.ScanResult

store/_filesystem.py
  ← (intended) ScanResult from scan write path
  → intelligence/context/_provider.py → IntelligenceContext

intelligence/platform/orchestrator.py
  → query/engine.py
  → repository/engine.py → knowledge/engine.py
  → reasoning/engine.py → correlation/engine.py → evolution/engine.py

intelligence/platform/platform.py
  → orchestrator.py + memory/memory.py + capabilities/engine.py
  → explainability/engine.py + impact/engine.py

memory/memory.py
  ← merge_scan(knowledge, dna, reasoning, correlation)
  → capabilities/engine.py

fabric/fabric.py
  → registry.py + organization.py
  → knowledge_engine.py → reasoning_engine.py
  → health.py, portfolio.py, risk.py, search.py

learning/fabric.py
  → snapshot.py + timeline.py + engines.py + feedback.py
  ← gen2_fabric.organization_*() APIs
```

---

## 8. Existing Architecture Docs (`docs/architecture/`)

| File | Subject |
|------|---------|
| `GA10_ARCH_BLUEPRINT.md` | Gen4 AI Engineering Copilot (interface only, consumes Gen1–3) |
| `GA9_ARCH_BLUEPRINT.md` | Gen3 Engineering Learning Platform (snapshots, timeline, engines) |
| `GA8_ARCH_BLUEPRINT.md` | Gen2 Engineering Intelligence Fabric (org federation) |
| `PLATFORM_CORE_MIGRATION_BLUEPRINT.md` | Engine migration to Platform Core contracts |
| `PLATFORM_CORE_V1_CERTIFICATION.md` | Platform Core v1 freeze certification |
| `PLATFORM_CORE_USAGE.md` | How to build engines on Platform Core |
| `PLATFORM_ENGINEERING_CONSTITUTION.md` | Highest-authority engineering principles |
| `ENGINEERING_PRINCIPLES.md` | Day-to-day engineering practice |
| `TRUST_FOUNDATION.md` | Trust pillars, compliance, store backend contract |
| `LESSONS_LEARNED.md` | Institutional engineering lessons |
| `V1_STABILIZATION_ROADMAP.md` | V1 production readiness (pipeline cleanup, legacy removal) |

**Related docs outside `docs/architecture/`:**

- `/home/mnvgowda/MNVProjects/codeCTO/docs/GA4_PERSISTENT_INTELLIGENCE_CLI_ARCHITECTURE.md` — Intelligence Store write/read planes, scan persistence design
- `/home/mnvgowda/MNVProjects/codeCTO/docs/GA3B_ENTERPRISE_SCALE_ARCHITECTURE_REVIEW.md` — Enterprise scale review

---

## 9. Architectural Observations

1. **Two intelligence layers coexist:** Pipeline-time modules (graph, reachability, ownership) run during scan; Gen1 analytical engines run post-scan on `IntelligenceContext` without filesystem I/O.

2. **Store write path gap:** Intelligence Store is fully implemented and tested, but `venruk scan` does not yet call `save_scan()`. Read-path migration started (`venruk attack-path` uses `IntelligenceContextProvider`).

3. **Gen1 entry point is frozen in design:** Docs and `platform.py` explicitly state consumers should use `EngineeringIntelligencePlatform`, not individual engines.

4. **Gen2 respects Gen1 authority:** `RepositoryMemory` is never duplicated; federation produces views (`OrganizationEntity`, `KnowledgeFederationResult`).

5. **Gen3 is strictly downstream:** `LearningFabric` captures Gen2 state into immutable SHA-256-chained snapshots; it never mutates Gen1/Gen2.

6. **Platform Core is the unifying layer:** `PlatformScope` namespaces identity across REPOSITORY → ORGANIZATION → ENTERPRISE; all generations inherit `PlatformResult`.

This map should be sufficient as a documentation baseline for onboarding, ADRs, or a formal architecture diagram update.
