# Venruk Product Architecture

**Version:** 1.0  
**Status:** Architecture Reference  
**Audience:** Engineers onboarding to Venruk, architects reviewing GA phases  
**Scope:** Complete product structure — how packages connect, data flows, and public entry points

---

## 1. What Venruk Is

Venruk is an **Engineering Intelligence Platform**. It scans codebases, persists what it learns, and builds progressively richer intelligence across four architectural generations:

| Generation | Question | Entry Point | Package |
|---|---|---|---|
| **Scan + Store** | What did we find in this repo? | `venruk scan` → `IntelligenceStore` | `store/`, `pipeline/`, `stages/` |
| **Gen 1** | What is true about **this repository**? | `EngineeringIntelligencePlatform` | `intelligence/` |
| **Gen 2** | What is true about the **organization**? | `EngineeringIntelligenceFabric` | `fabric/` |
| **Gen 3** | What **changed over time**? | `LearningFabric` | `learning/` |
| **Gen 4** (planned) | Natural-language interface | Copilot Kernel | Blueprint only — `GA10_ARCH_BLUEPRINT.md` |

All generations share **Platform Core** (`venruk.platform`) — frozen contracts for identity, trust, metrics, and results.

---

## 2. Architecture Stack (Bird's Eye View)

```mermaid
flowchart TB
    subgraph L_MINUS1["Layer −1: Platform Core (FROZEN)"]
        PC["venruk.platform<br/>PlatformResult · generate_id() · PlatformScope · PlatformProvenance"]
    end

    subgraph L0["Layer 0: Scan Execution"]
        CLI["CLI: venruk scan"]
        SS["app.ScanService"]
        PL["ScanPipeline + Stages"]
        SR["ScanResult"]
    end

    subgraph L1["Layer 1: Persistence (GA-4)"]
        ST["IntelligenceStore<br/>.venruk/store/"]
        ICP["IntelligenceContextProvider"]
        IC["IntelligenceContext"]
    end

    subgraph L2["Layer 2: Gen 1 — Repository Intelligence (GA-4 → GA-7)"]
        RQE["RepositoryQueryEngine"]
        ENG["Engine Chain:<br/>Repo Intel → Knowledge → Reasoning → Correlation → Evolution"]
        EIP["EngineeringIntelligencePlatform ★"]
        RM["RepositoryMemory"]
    end

    subgraph L3["Layer 3: Gen 2 — Organization Fabric (GA-8)"]
        EIF["EngineeringIntelligenceFabric ★"]
        OM["OrganizationMemory"]
        KFE["KnowledgeFederationEngine"]
        ORE["OrganizationReasoningEngine"]
    end

    subgraph L4["Layer 4: Gen 3 — Learning Platform (GA-9)"]
        LF["LearningFabric ★"]
        SNAP["SnapshotStore + LearningRegistry"]
        TL["TimelineIndex"]
    end

    subgraph L5["Layer 5: Gen 4 — Copilot (PLANNED)"]
        COP["AI Engineering Copilot<br/>consumes Gen1/2/3 only"]
    end

    PC --> L2 & L3 & L4
    CLI --> SS --> PL --> SR
    SR -.->|"intended write"| ST
    ST --> ICP --> IC
    IC --> RQE --> ENG --> EIP
    EIP --> RM
    RM --> EIF
    OM --> EIF
    EIF --> KFE & ORE
    EIF --> LF
    LF --> SNAP & TL
    EIP & EIF & LF --> COP
```

**Dependency rule:** Each layer consumes the layer below. No layer modifies frozen layers above its scope.

---

## 3. Package Map

```
src/venruk/
│
├── platform/              ★ Platform Core v1 (FROZEN — all engines inherit from here)
│
├── core/                  Scan domain models (ScanResult, Finding, Severity)
├── app/                   ScanService — application entry for scans
├── pipeline/              ScanPipeline + PipelineContext
├── stages/                Discovery → Scanner → Correlation → Graph → Enrichment → Risk
├── scanners/ parsers/ scoring/ reports/ fixes/ ai/ plugins/ cli/
│
├── store/                 ★ Intelligence Store (GA-4) — persistence abstraction
│   ├── _filesystem.py     FilesystemStore → .venruk/store/
│   ├── _factory.py        StoreFactory
│   └── _discovery.py      discover_store(), get_or_create_store()
│
├── intelligence/          ★ Generation 1 — Repository Intelligence
│   ├── context/           IntelligenceContext + Provider (GA-4C read boundary)
│   ├── query/             RepositoryQueryEngine (GA-4D)
│   ├── repository/        RepositoryIntelligenceEngine, DNA, Patterns (GA-5A/B/C)
│   ├── knowledge/         KnowledgeEngine, KnowledgeGraph (GA-5D)
│   ├── reasoning/         ReasoningEngine (GA-6A)
│   ├── correlation/       CorrelationEngine (GA-6B)
│   ├── evolution/         EvolutionEngine (GA-6C)
│   ├── platform/          Orchestrator (GA-7A) + Platform API (GA-7D) ★ Gen1 entry
│   ├── memory/            RepositoryMemory, SemanticGraph (GA-7B)
│   ├── capabilities/      CapabilityEngine, Catalog, Duplicates (GA-7C)
│   ├── explainability/    ExplainabilityEngine (GA-7E)
│   ├── impact/            ImpactPlatform, SimulationEngine (GA-7F)
│   └── [pipeline modules] graph.py, reachability_analyzer.py, ownership.py, …
│
├── fabric/                ★ Generation 2 — Organization Intelligence Fabric
│   ├── fabric.py          EngineeringIntelligenceFabric ★ Gen2 entry
│   ├── registry.py        RepositoryRegistry
│   ├── descriptor.py      RepositoryDescriptor
│   ├── organization.py    OrganizationMemory
│   ├── knowledge_engine.py KnowledgeFederationEngine
│   ├── reasoning_engine.py OrganizationReasoningEngine
│   ├── health.py portfolio.py risk.py search.py completion.py
│   └── federation.py
│
└── learning/              ★ Generation 3 — Engineering Learning Platform
    ├── fabric.py          LearningFabric ★ Gen3 entry
    ├── snapshot.py        SnapshotStore, LearningRegistry, snapshot types
    ├── timeline.py        TimelineIndex, TimelineEvent
    ├── engines.py         Pattern, Trend, Evolution, Outcome, HistoricalSearch
    ├── feedback.py evidence.py policy.py session.py
    └── __init__.py
```

---

## 4. Complete Data Flow

### 4.1 Scan Execution (Write Plane — Runtime)

This is what happens when you run `venruk scan`:

```mermaid
flowchart LR
    subgraph Entry
        CLI["venruk scan"]
        ORCH["core.Orchestrator"]
        SS["app.ScanService"]
    end

    subgraph Pipeline
        D["DiscoveryStage"]
        SC["ScannerStage"]
        CO["CorrelationStage"]
        G["GraphStage"]
        E["EnrichmentStage"]
        R["RiskStage"]
    end

    subgraph PostPipeline["Post-Pipeline (ScanService)"]
        TD["TechDebtPredictor"]
        OW["OwnershipEngine"]
        RA["RiskAttributionEngine"]
        SC2["scoring.engine"]
    end

    subgraph Output
        SR["ScanResult<br/>findings + scores + metadata"]
    end

    CLI --> ORCH --> SS
    SS --> D --> SC --> CO --> G --> E --> R
    R --> TD --> OW --> RA --> SC2 --> SR
```

**Pipeline-time intelligence** (runs during scan, not Gen1 engines):

| Module | File | Role |
|---|---|---|
| Knowledge Graph | `intelligence/graph.py` + `stages/graph.py` | AST → nodes/edges |
| Call Sites | `intelligence/callsite_collector.py` | CallSite collection |
| Reachability | `intelligence/reachability_analyzer.py` | Entrypoint → finding reachability |
| Attack Paths | `intelligence/attack_path_builder.py` | Reachability → attack paths |
| Ownership | `intelligence/ownership.py` | CODEOWNERS → finding.owner |
| Risk Attribution | `intelligence/risk_attribution.py` | Risk by owner/team |
| Tech Debt | `intelligence/tech_debt.py` | Architecture findings |

---

### 4.2 Persistence (Intelligence Store — GA-4)

```mermaid
flowchart TB
    SR["ScanResult"]
    FS["FilesystemStore<br/>store/_filesystem.py<br/>.venruk/store/scans/"]
    IDX["index.json + latest pointer"]
    ICP["IntelligenceContextProvider<br/>intelligence/context/_provider.py"]
    IC["IntelligenceContext<br/>(immutable read model)"]

    SR -->|"save_scan() — intended"| FS
    FS --> IDX
    FS -->|"load_scan() / load_latest()"| ICP
    ICP --> IC
```

**Important:** `save_scan()` is implemented and tested, but **`venruk scan` does not yet call it**. The store read path is active (e.g. `venruk attack-path` uses `IntelligenceContextProvider`). Wiring scan → store is the remaining GA-4 integration step.

---

### 4.3 Gen 1 Analytical Pipeline (Read Plane)

Once `IntelligenceContext` exists, Gen1 engines run **without re-scanning or filesystem traversal**:

```mermaid
flowchart TB
    IC["IntelligenceContext<br/>(GA-4C)"]
    RQE["RepositoryQueryEngine<br/>(GA-4D)<br/>intelligence/query/"]
    RIE["RepositoryIntelligenceEngine<br/>(GA-5A/B/C)<br/>intelligence/repository/"]
    KE["KnowledgeEngine<br/>(GA-5D)<br/>intelligence/knowledge/"]
    RE["ReasoningEngine<br/>(GA-6A)<br/>intelligence/reasoning/"]
    CE["CorrelationEngine<br/>(GA-6B)<br/>intelligence/correlation/"]
    EE["EvolutionEngine<br/>(GA-6C)<br/>intelligence/evolution/"]

    IC --> RQE
    RQE --> RIE
    RIE -->|"DNA + Patterns"| KE
    KE --> RE
    RE --> CE
    CE --> EE
```

**Orchestration:**

```mermaid
flowchart TB
    ORC["EngineeringIntelligenceOrchestrator<br/>(GA-7A)<br/>intelligence/platform/orchestrator.py"]
    EIP["EngineeringIntelligencePlatform<br/>(GA-7D) ★ CANONICAL GEN1 ENTRY<br/>intelligence/platform/platform.py"]

    subgraph LazyEngines["Lazy-loaded on first access"]
        RM["RepositoryMemory (GA-7B)"]
        CAP["RepositoryCapabilityEngine (GA-7C)"]
        EXP["ExplainabilityEngine (GA-7E)"]
        IMP["ImpactPlatform (GA-7F)"]
    end

    ORC --> EIP
    EIP --> RM & CAP & EXP & IMP
```

**Rule:** Consumers must use `EngineeringIntelligencePlatform` — not individual engines directly.

---

### 4.4 Repository Memory Accumulation (GA-7B)

```mermaid
flowchart LR
    subgraph Inputs["Per-scan outputs"]
        KC["EngineeringKnowledgeContext"]
        DNA["RepositoryDNA"]
        RR["ReasoningResult"]
        CR["CorrelationResult"]
    end

    RM["RepositoryMemory.merge_scan()"]
    PSG["PersistentSemanticGraph"]
    SI["SemanticIndex"]
    CAP["RepositoryCapabilityEngine"]

    KC & DNA & RR & CR --> RM
    RM --> PSG & SI
    PSG --> CAP
```

Memory is **append-only institutional knowledge** — capabilities, entities, similarity, knowledge reuse.

---

### 4.5 Gen 2 Organization Fabric (GA-8)

```mermaid
flowchart TB
    subgraph Registration
        RD["RepositoryDescriptor<br/>fabric/descriptor.py"]
        RR["RepositoryRegistry<br/>fabric/registry.py"]
        OM["OrganizationMemory<br/>fabric/organization.py"]
    end

    EIF["EngineeringIntelligenceFabric ★<br/>fabric/fabric.py"]

    subgraph Federation["Federation Engines"]
        KFE["KnowledgeFederationEngine<br/>fabric/knowledge_engine.py"]
        ORE["OrganizationReasoningEngine<br/>fabric/reasoning_engine.py"]
    end

    subgraph OrgIntel["Organization Intelligence (GA-8D)"]
        OHE["OrganizationHealthEngine"]
        EPE["EngineeringPortfolioEngine"]
        OSE["OrganizationSearchEngine"]
        ORK["OrganizationRiskEngine"]
        CE2["CapabilityExplorer + RecommendationCenter + Reports"]
    end

    RM2["RepositoryMemory (Gen1)<br/>one per repo — authoritative"]

    RD --> RR --> EIF
    RM2 -->|"notify_scan_complete()"| OM
    OM --> EIF
    EIF --> KFE --> ORE
    EIF --> OHE & EPE & OSE & ORK & CE2
```

**Federation principle:** OrganizationMemory **coordinates** — it never duplicates RepositoryMemory graphs.

---

### 4.6 Gen 3 Learning Platform (GA-9)

```mermaid
flowchart TB
    EIF["EngineeringIntelligenceFabric (Gen2)"]
    LF["LearningFabric ★<br/>learning/fabric.py"]

    subgraph Capture
        SNAP["OrganizationSnapshot<br/>HealthSnapshot · KnowledgeSnapshot · …"]
        REG["LearningRegistry<br/>learning/snapshot.py"]
        TL["TimelineIndex<br/>learning/timeline.py"]
    end

    subgraph Engines["Learning Engines"]
        PAT["PatternEngine"]
        TRD["TrendEngine"]
        EVO["EvolutionEngine"]
        OUT["OutcomeEngine"]
        HIS["HistoricalSearchEngine"]
        FB["RecommendationFeedbackEngine"]
        EG["EvidenceGraph"]
    end

    EIF -->|"snapshot_now()"| LF
    LF --> SNAP --> REG
    REG --> TL
    REG --> PAT & TRD & EVO & OUT & HIS
    FB --> EG
```

**Rule:** Gen3 is append-only snapshot history. It **never modifies** Gen1 or Gen2.

---

## 5. Platform Core — The Foundation

```mermaid
flowchart TB
    PA["PlatformArtifact"]
    PR["PlatformResult"]
    PV["PlatformVersion"]
    PP["PlatformProvenance"]
    PM["PlatformMetrics"]
    PD["PlatformDiagnostics"]
    PS["PlatformScope<br/>REPOSITORY · ORGANIZATION · GLOBAL"]
    GID["generate_id(scope, …)"]

    PA --> PR & PM & PD
    PR --> PV & PP
    PS --> GID

    subgraph Consumers["Every engine inherits PlatformResult"]
        G1["Gen1 engines"]
        G2["Gen2 fabric"]
        G3["Gen3 learning"]
    end

    PR --> G1 & G2 & G3
```

| Contract | Purpose | File |
|---|---|---|
| `PlatformResult` | Base for every engine output | `platform/__init__.py` |
| `PlatformScope` | Namespaces IDs (repo vs org) | `platform/__init__.py` |
| `generate_id()` | Deterministic SHA-256 IDs | `platform/__init__.py` |
| `PlatformProvenance` | Who produced what, when | `platform/__init__.py` |
| `PlatformTimer` | Performance measurement | `platform/__init__.py` |

**Status:** Platform Core v1 is **certified and frozen**. See `PLATFORM_CORE_V1_CERTIFICATION.md`.

---

## 6. File-to-File Connection Map

### Scan path

```
cli/app.py
  └── core/orchestrator.py
        └── app/scan_service.py
              ├── pipeline/pipeline.py
              │     └── stages/{discovery,scanning,correlation,graph,enrichment,risk}.py
              ├── intelligence/{graph,reachability,ownership,risk_attribution,tech_debt}.py
              └── scoring/engine.py
                    └── core/models.py → ScanResult
```

### Store → Context → Query

```
store/_factory.py → store/_filesystem.py
  └── intelligence/context/_provider.py
        └── intelligence/context/_context.py → IntelligenceContext
              └── intelligence/query/engine.py → RepositoryQueryEngine
```

### Gen1 engine chain

```
intelligence/platform/orchestrator.py
  ├── intelligence/query/engine.py
  ├── intelligence/repository/engine.py
  │     └── intelligence/repository/knowledge.py → RepositoryKnowledge
  ├── intelligence/knowledge/engine.py
  ├── intelligence/reasoning/engine.py
  ├── intelligence/correlation/engine.py
  └── intelligence/evolution/engine.py

intelligence/platform/platform.py  (wraps orchestrator + adds memory/capabilities/explain/impact)
  ├── intelligence/memory/memory.py
  ├── intelligence/capabilities/engine.py
  ├── intelligence/explainability/engine.py
  └── intelligence/impact/engine.py
```

### Gen2 fabric

```
fabric/fabric.py
  ├── fabric/registry.py + fabric/descriptor.py
  ├── fabric/organization.py
  ├── fabric/knowledge_engine.py → fabric/knowledge.py
  ├── fabric/reasoning_engine.py → fabric/reasoning.py
  ├── fabric/health.py
  ├── fabric/portfolio.py
  ├── fabric/risk.py
  ├── fabric/search.py
  └── fabric/completion.py
```

### Gen3 learning

```
learning/fabric.py
  ├── learning/snapshot.py
  ├── learning/timeline.py
  ├── learning/engines.py
  ├── learning/feedback.py
  └── learning/evidence.py
  ← consumes fabric/fabric.py APIs via snapshot_now()
```

---

## 7. Public Entry Points (Consumer Guide)

| What you need | Import | Package |
|---|---|---|
| Run a scan | `core.Orchestrator` or `app.ScanService` | `venruk` |
| Open intelligence store | `store.StoreFactory.resolve()` | `venruk.store` |
| Load scan without re-scanning | `IntelligenceContextProvider.load_latest()` | `venruk.intelligence.context` |
| Query findings/risk/reachability | `RepositoryQueryEngine` | `venruk.intelligence.query` |
| **Full repo intelligence (Gen1)** | `EngineeringIntelligencePlatform` | `venruk.intelligence.platform` |
| **Org intelligence (Gen2)** | `EngineeringIntelligenceFabric` | `venruk.fabric.fabric` |
| **Historical learning (Gen3)** | `LearningFabric` | `venruk.learning` |
| Platform contracts | `venruk.platform` | `venruk.platform` |

### Recommended usage patterns

```python
# ── Gen 1: Single repository ──────────────────────────────────────────────
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform import EngineeringIntelligencePlatform, PlatformConfig
from venruk.store import StoreFactory

store = StoreFactory.resolve(project_root)
result = IntelligenceContextProvider(store).load_latest()
platform = EngineeringIntelligencePlatform(context=result.context)
analysis = platform.analyze()

# ── Gen 2: Organization ───────────────────────────────────────────────────
from venruk.fabric.fabric import EngineeringIntelligenceFabric
from venruk.fabric.descriptor import RepositoryDescriptor

fabric = EngineeringIntelligenceFabric()
fabric.register_repository(descriptor)
fabric.notify_scan_complete(repo_id, scan_id, memory=repo_memory)
health = fabric.organization_health_report()
knowledge = fabric.organization_knowledge()

# ── Gen 3: Learning over time ─────────────────────────────────────────────
from venruk.learning import LearningFabric

lf = LearningFabric()
ref = lf.snapshot_now(fabric)
patterns = lf.patterns(org_id)
trends = lf.trends(org_id)
```

---

## 8. GA Phase → Code Mapping

| GA Phase | What it built | Primary files |
|---|---|---|
| GA-4A–D | Intelligence Store + Context + Query | `store/`, `intelligence/context/`, `intelligence/query/` |
| GA-5A | Repository Intelligence Engine | `intelligence/repository/engine.py` |
| GA-5B | Pattern capability | `intelligence/repository/capabilities/pattern.py` |
| GA-5C | Repository DNA | `intelligence/repository/capabilities/dna.py` |
| GA-5D | Knowledge Engine | `intelligence/knowledge/` |
| GA-6A | Reasoning Engine | `intelligence/reasoning/` |
| GA-6B | Correlation Engine | `intelligence/correlation/` |
| GA-6C | Evolution Engine | `intelligence/evolution/` |
| GA-7A | Orchestrator | `intelligence/platform/orchestrator.py` |
| GA-7B | Repository Memory | `intelligence/memory/` |
| GA-7C | Capability Intelligence | `intelligence/capabilities/` |
| GA-7D | Unified Platform API | `intelligence/platform/platform.py` |
| GA-7E | Explainability | `intelligence/explainability/` |
| GA-7F | Impact & Simulation | `intelligence/impact/` |
| GA-7.2 | Platform Core | `platform/__init__.py` |
| GA-8A | Fabric Foundation | `fabric/{fabric,registry,descriptor,organization}.py` |
| GA-8B | Knowledge Federation | `fabric/knowledge_engine.py` |
| GA-8C | Organization Reasoning | `fabric/reasoning_engine.py` |
| GA-8D | Org Intelligence Platform | `fabric/{health,portfolio,risk,search,completion}.py` |
| GA-9 | Learning Platform | `learning/` |
| GA-10 | Copilot (planned) | `docs/architecture/02-generations/GA10_ARCH_BLUEPRINT.md` |

---

## 9. Two Intelligence Layers (Common Confusion)

Venruk has **two distinct intelligence layers** that are easy to conflate:

```mermaid
flowchart TB
    subgraph LayerA["Layer A: Pipeline-Time Intelligence (during scan)"]
        G["KnowledgeGraph"]
        R["ReachabilityAnalyzer"]
        A["AttackPathBuilder"]
        O["OwnershipEngine"]
        T["TechDebtPredictor"]
    end

    subgraph LayerB["Layer B: Gen1 Analytical Engines (after scan)"]
        RQE2["RepositoryQueryEngine"]
        KE2["KnowledgeEngine"]
        RE2["ReasoningEngine"]
        CE2["CorrelationEngine"]
    end

    SCAN["venruk scan"] --> LayerA
    LayerA --> SR2["ScanResult"]
    SR2 --> ST2["IntelligenceStore"]
    ST2 --> IC2["IntelligenceContext"]
    IC2 --> LayerB
```

| | Pipeline-Time | Gen1 Engines |
|---|---|---|
| **When** | During `venruk scan` | After scan, on loaded context |
| **Input** | Source files, AST, git | `IntelligenceContext` (indexed) |
| **Output** | Graph, reachability, findings | Decisions, initiatives, DNA, memory |
| **Filesystem I/O** | Yes (reads repo) | No (`PLATFORM_INVARIANT_NO_TRAVERSAL`) |
| **Package** | `stages/`, `intelligence/graph.py`, etc. | `intelligence/{query,knowledge,reasoning,...}` |

---

## 10. Trust & Architectural Invariants

From `PLATFORM_ENGINEERING_CONSTITUTION.md` and engine docstrings:

1. **Federation, not centralization** — Gen2 coordinates; Gen1 owns per-repo intelligence
2. **No traversal in Gen1 engines** — if data exists in `RepositoryQueryEngine`, do not re-read the filesystem
3. **Immutable outputs** — all engine results are frozen dataclasses
4. **Deterministic IDs** — `generate_id()` with SHA-256, scoped by `PlatformScope`
5. **Append-only memory** — `RepositoryMemory.merge_scan()` never deletes history
6. **Gen3 never mutates Gen1/Gen2** — snapshots are immutable chains
7. **Platform Core is frozen** — extend via composition, not modification

---

## 11. Known Integration Gaps

| Gap | Status | Impact |
|---|---|---|
| `venruk scan` → `save_scan()` | Not wired | Scans are not persisted to Intelligence Store by default |
| Legacy `.venruk/cache.json` | Still exists | Dashboard may use old cache path |
| Gen4 Copilot | Blueprint only | No implementation yet |

These are integration tasks, not architectural redesigns.

---

## 12. Related Architecture Documents

| Document | Subject |
|---|---|
| `PLATFORM_ENGINEERING_CONSTITUTION.md` | Highest-authority engineering principles |
| `TRUST_FOUNDATION.md` | 17 trust pillars |
| `PLATFORM_CORE_V1_CERTIFICATION.md` | Platform Core freeze |
| `PLATFORM_CORE_USAGE.md` | How to build on Platform Core |
| `GA8_ARCH_BLUEPRINT.md` | Gen2 design |
| `GA9_ARCH_BLUEPRINT.md` | Gen3 design |
| `GA10_ARCH_BLUEPRINT.md` | Gen4 Copilot design |
| `V1_STABILIZATION_ROADMAP.md` | Production readiness |

---

## 13. Quick Mental Model

```
Scan the repo
    ↓
Persist ScanResult (Intelligence Store)
    ↓
Load IntelligenceContext (read boundary)
    ↓
Gen1: Analyze one repo → decisions, memory, capabilities, impact
    ↓
Gen2: Federate many repos → org health, portfolio, risks, search
    ↓
Gen3: Snapshot over time → patterns, trends, outcomes, history
    ↓
Gen4: Ask in natural language (planned)
```

**Platform Core** sits underneath all of this — every box produces `PlatformResult` objects with trust metadata.

---

*This document is the canonical product architecture overview. For generation-specific deep dives, see the GA blueprints in this directory.*
