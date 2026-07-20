# Venruk Knowledge Graphs — Architecture & Concepts

**Audience:** Engineering, product, and GTM  
**Status:** Educational reference  
**Last updated:** 2026-07-18

---

## Executive summary

**Yes, Venruk builds graph nodes — but not the same way graphify does, and not for the same purpose.**

| | **graphify** | **Venruk KG** |
|---|---|---|
| **What it is** | Dev tool for agent/code navigation | Product intelligence layer |
| **Scope** | One workspace (this repo) | Per-repo scan → memory → org federation |
| **Nodes** | Symbols, files, inferred communities | Files, callables, findings, teams, services, attack paths |
| **Edges** | AST imports, inferred deps | `CALLS`, `CONTAINS`, `OWNS`, `EXPLOITS`, `RESPONSIBLE_FOR` |
| **Security** | None | Entrypoints, reachability, attack paths, risk attribution |
| **Storage** | `graphify-out/graph.json` | In-memory during scan + persistent memory + org federation |
| **When built** | `graphify update .` | Scan pipeline + knowledge engine + federation |

**graphify** helps *you* explore code. **Venruk's graphs** help the *platform* reason about risk across your engineering estate.

---

## The five layers

```mermaid
flowchart TB
  subgraph scan ["Layer 1 — Per-repo scan graph (runtime)"]
    AST[PythonGraphBuilder / AST]
    FIND[Findings injected]
    OWN[Ownership enrichment]
    RISK[Reachability + attack paths]
    AST --> FIND --> OWN --> RISK
  end

  subgraph ekl ["Layer 2 — Engineering Knowledge Layer"]
    ENT[Entities: service, module, pattern, finding...]
    REL[Relationships: depends_on, owns, mitigates...]
  end

  subgraph mem ["Layer 3 — Repository Memory (cross-scan)"]
    PSG[PersistentSemanticGraph]
    ID[Stable entity identity across scans]
  end

  subgraph org ["Layer 4 — Organization federation"]
    FED[KnowledgeFederationEngine]
    OE[OrganizationEntity per repo contribution]
  end

  subgraph explain ["Layer 5 — Evidence / reasoning"]
    EG[EvidenceGraph: finding → decision → correlation]
  end

  scan --> ekl
  scan --> mem
  mem --> org
  ekl --> explain
```

---

## Layer 1: Repository Knowledge Graph (core scan graph)

Built **once per repo per scan** via the pipeline:

```
Discovery → Scanner → Correlation → GraphStage → Enrichment → RiskStage
```

### Key modules

| Component | Path | Role |
|-----------|------|------|
| `KnowledgeGraph` | `src/venruk/intelligence/graph.py` | NetworkX `DiGraph`; repo-scoped code + security graph |
| Schema contract | `src/venruk/intelligence/graph_schema.py` | `kg.v1`, node/edge metadata, callable identity |
| AST builder | `src/venruk/intelligence/ast_builder.py` | `PythonGraphBuilder` — FILE/CLASS/FUNCTION/API + CALLS |
| Pipeline stage | `src/venruk/stages/graph.py` | `GraphStage` — sole owner of file-node identity |
| Enrichment | `src/venruk/stages/enrichment.py` | Ownership nodes/edges |
| Risk / reachability | `src/venruk/stages/risk.py` | Entrypoints → reachability → attack paths |
| Attack paths | `src/venruk/intelligence/attack_path_builder.py` | Materializes `AttackPath` from reachability |
| Reachability | `src/venruk/intelligence/reachability_analyzer.py` | BFS from entrypoints to findings |

### Node types

From `src/venruk/intelligence/graph.py`:

- **Code structure:** `FILE`, `CLASS`, `FUNCTION`, `API`, `DEPENDENCY`
- **Architecture:** `SERVICE`, `DATABASE`, `CLOUD_RESOURCE`
- **Security:** `VULNERABILITY`, `SECRET` (findings become nodes)
- **Org/ownership:** `TEAM`, `OWNER`, `BUSINESS_UNIT`
- **Root:** `REPOSITORY`

### Edge types

- `CALLS`, `IMPORTS`, `CONTAINS` — code structure
- `EXPLOITS` — path from entrypoint to finding
- `OWNS`, `RESPONSIBLE_FOR`, `RISK_ATTRIBUTED_TO` — ownership + accountability
- `EXPOSES` — surface area

### Node ID scheme

- `file:<posix-path>`
- `func:<path>:<name>` (legacy; canonical alias `callable:python:...`)
- `class:<path>:<name>`
- `team:<name>`, `owner:<name>`
- Finding nodes: scanner UUID (no prefix)

`GraphStage` is the **sole owner of file-node identity** — no other stage creates `file:` nodes. That keeps the graph consistent for reachability.

---

## Layer 2: Engineering Knowledge Graph (EKG — platform vision)

Architecture reference:  
`docs/architecture/06-Venruk_VPAS/PART_03_PLATFORM_INTELLIGENCE/34_ENGINEERING_KNOWLEDGE_GRAPH.md`

The **Engineering Knowledge Graph (EKG)** is the canonical platform model:

> *"Every Intelligence Domain contributes structured engineering knowledge into the EKG."*

Sub-graphs span:

- Repository, Security, Architecture, Quality, Delivery, Infrastructure
- AI Engineering, Business, Organization, Dependency, Trust, Ownership, Historical, Evolution

### Engineering Knowledge Layer (implemented)

| Component | Path | Role |
|-----------|------|------|
| `KnowledgeEngine` | `src/venruk/intelligence/knowledge/engine.py` | Orchestrates entity ingestion |
| `KnowledgeRegistry` | `src/venruk/intelligence/knowledge/registry.py` | Mutable accumulator per scan |
| `KnowledgeEntity` | `src/venruk/intelligence/knowledge/entity.py` | Immutable engineering facts |
| `KnowledgeGraph` (entity view) | `src/venruk/intelligence/knowledge/graph.py` | Immutable adjacency view over registry |

Entity types include: `repository`, `module`, `service`, `capability`, `finding`, `pattern`, `compliance_control`, `team`, etc.

Relationship verbs: `depends_on`, `owns`, `mitigates`, `violates`, `evolves_into`, `supersedes`, …

**Note:** Two classes named `KnowledgeGraph` exist:

1. NetworkX repo graph — `src/venruk/intelligence/graph.py`
2. Entity adjacency graph — `src/venruk/intelligence/knowledge/graph.py`

---

## Layer 3: Repository Memory (persistence across scans)

The scan graph lives in memory (`ScanService.last_graph`) unless exported. **Long-term intelligence** goes through **Repository Memory**:

| Component | Path | Role |
|-----------|------|------|
| `PersistentSemanticGraph` | `src/venruk/intelligence/memory/graph.py` | Append-only semantic graph |
| `MemoryNode` / `MemoryEdge` | `src/venruk/intelligence/memory/models.py` | Versioned, provenance-rich nodes/edges |
| Identity | `src/venruk/intelligence/memory/identity.py` | Physical / logical / semantic identity |

**Scan graph = snapshot of one run.**  
**Memory graph = evolving repo intelligence.**

---

## Layer 4: Organization knowledge (multi-repo)

**Single scan = one repo graph.** Org scope is **federated**, not one giant in-scan graph.

From `src/venruk/fabric/knowledge.py`:

> *RepositoryMemory is authoritative. OrganizationKnowledge is a federated VIEW over multiple RepositoryMemory instances. Nothing in this module owns intelligence — it federates it.*

| Component | Path | Role |
|-----------|------|------|
| `EngineeringIntelligenceFabric` | `src/venruk/fabric/fabric.py` | Org entry point |
| `KnowledgeFederationEngine` | `src/venruk/fabric/knowledge_engine.py` | Merges repo memories by `(entity_type, entity_name)` |
| Org models | `src/venruk/fabric/knowledge.py` | `OrganizationEntity`, `KnowledgeSource`, conflicts |

Flow:

1. Each repo scan → Repository Memory
2. `KnowledgeFederationEngine.federate(repo_memories)` merges by `(entity_type, entity_name)`
3. `OrganizationEntity` carries `KnowledgeSource` per contributing repo (provenance preserved)
4. CLI: `venruk graph merge` composes exported JSON graphs manually

```mermaid
flowchart LR
  R1[auth-service memory]
  R2[platform-api memory]
  R3[payments-core memory]
  FED[KnowledgeFederationEngine]
  ORG[OrganizationEntity: jwt-bypass pattern]
  R1 --> FED
  R2 --> FED
  R3 --> FED
  FED --> ORG
```

Example: **jwt-bypass across 3 repos** is an org-level pattern — not by re-parsing everything in one graph, but by **federating repo memories** with provenance.

---

## Layer 5: Evidence & reasoning graphs

| Component | Path | Role |
|-----------|------|------|
| `EvidenceGraph` | `src/venruk/intelligence/explainability/evidence_graph.py` | Audit chain: Finding → Decision → Correlation |
| `ReasoningGraphContext` | `src/venruk/reasoning/graph.py` | Lightweight slice for reasoning engines |
| `CorrelationEngine` | `src/venruk/intelligence/correlation/engine.py` | Multi-signal correlation (GA-6B) |
| Query API | `src/venruk/intelligence/knowledge_graph_query.py` | VPAS §34 workspace queries |

---

## Advanced concepts

### 1. Reachability analysis

BFS from **entrypoints** (API routes, CLI handlers, Celery tasks) through resolved call edges to findings.

Verdicts: `REACHABLE`, `UNREACHABLE`, `UNKNOWN` (depth limit / ambiguous calls).

Uses `CallSiteReport` (RESOLVED / AMBIGUOUS / UNRESOLVED) — not just raw `CALLS` edges.

### 2. Attack paths

Materialized from reachability — **does not re-traverse**.

Each `AttackPath` (`src/venruk/intelligence/reachability_models.py`) has:

- Ordered node path: entrypoint → … → finding
- Confidence + explain text
- Deterministic ID: `sha256(entrypoint | path | finding)[:16]`

Severity lives on the **finding**, not the path. The path answers *how* it's reachable.

### 3. Callable identity (collision-safe)

Legacy `func:path:name` can collide (two classes, same method name).

Canonical: `callable:python:path:qualified_name:start-end` with alias metadata.

### 4. Correlation (two stages)

- **Pipeline `CorrelationStage`** — dedupe, fingerprint, group root causes *before* graph build
- **`CorrelationEngine` (GA-6B)** — multi-signal correlation over knowledge context → clusters, initiatives

### 5. Ownership graph

Resolution chain: CODEOWNERS → service metadata → git history → blame → fallback.

Adds `TEAM`/`OWNER` nodes; `OWNS`, `RESPONSIBLE_FOR`, `RISK_ATTRIBUTED_TO` edges.

### 6. Evidence graph

Audit chain: Finding → Decision → Correlation → Recommendation — for explainability, not traversal.

---

## Do we create nodes like graphify for repo or org?

| Scope | Creates nodes? | How |
|---|---|---|
| **Single repo scan** | Yes | NetworkX `KnowledgeGraph` — files, callables, findings, teams |
| **Cross-scan (same repo)** | Yes | Memory layer — stable identities, versioned nodes/edges |
| **Org (multi-repo)** | Yes, federated | `OrganizationEntity` — merged view with per-repo `KnowledgeSource` |
| **graphify** | Yes, but different | AST symbols for dev navigation only |

- **Repo node:** yes — `REPOSITORY` is a node type; the graph is rooted at the scanned repo.
- **Org node:** not as one monolithic in-pipeline graph. Org intelligence is a **federated view** over repo memories, with provenance and conflict handling.

---

## Storage summary

| What | Where | Format |
|------|-------|--------|
| Runtime scan graph | `PipelineContext.graph` → `ScanService.last_graph` | NetworkX `DiGraph` in memory |
| Export | `KnowledgeGraph.export_json()` | JSON (`venruk-graph.json` via CLI) |
| Mermaid viz | `KnowledgeGraph.export_mermaid()` | Text |
| Engineering knowledge | `EngineeringKnowledgeContext` | In-memory registry; version `knowledge/1.0` |
| Repository memory | `PersistentSemanticGraph` / `RepositoryMemory` | Append-only nodes/edges; `graph/1.0` |
| Org federation | `KnowledgeFederationResult` | Immutable DTOs; references repo memories |
| graphify | `graphify-out/graph.json` | Separate dev artifact |

The scan pipeline graph is **not automatically persisted to disk** during a normal scan — it stays on `last_graph` unless exported. Long-term cross-scan persistence goes through the **memory layer**.

---

## Mental model

```
graphify          = "Where is this function?" (dev map)
Repo KG           = "How can an attacker reach this finding?" (security graph)
Repository Memory = "What did we learn about this repo over time?" (memory)
Org federation    = "Which repos share this pattern?" (org brain)
EKG vision        = "How does all engineering knowledge connect?" (platform canon)
```

---

## Related reading

- `docs/architecture/06-Venruk_VPAS/PART_03_PLATFORM_INTELLIGENCE/34_ENGINEERING_KNOWLEDGE_GRAPH.md` — EKG architecture freeze
- `src/venruk/intelligence/graph.py` — Repository Knowledge Graph engine
- `src/venruk/fabric/knowledge.py` — Organization federation models
- `src/venruk/intelligence/reachability_analyzer.py` — Reachability BFS
- `src/venruk/intelligence/attack_path_builder.py` — Attack path materialization
- `.cursor/rules/graphify.mdc` — graphify dev-tool rule (orthogonal to product KG)
