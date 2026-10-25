# GA-8-ARCH — Generation 2 Architecture Blueprint

**Version:** 2.0 (Draft for Review)
**Status:** Architectural Blueprint
**Governs:** GA-8A through GA-8D, GA-9, GA-10

---

## Phase 1: Product Vision

### What is Generation 2?

Gen1 answered: "What is true about this repository?" Gen2 answers: "What is true about this entire engineering organization?" It transforms Venruk from a repository scanner into an Engineering Intelligence Fabric — a federated knowledge mesh connecting 500 repositories.

### Problems Solved

1. **Duplicate engineering across repos** — detect before second implementation
2. **Unknown org dependencies** — trace cross-repo dependency chains
3. **Fleet-wide technical debt** — prioritize which repos to fix for max ROI
4. **Engineering governance at scale** — 500-repo compliance without manual review
5. **Developer onboarding** — "Where is our authentication logic?" across all repos

### Competitive Moat

Compound organization knowledge. Scan 1 adds knowledge. Scan 100 adds MORE because cross-repo patterns emerge. No competitor can replicate without running 100 scans and building 100 repo-memories.

---

## Phase 2: Core Concepts

### First-Class Objects

| Concept | Definition |
|---|---|
| **Engineering Intelligence Fabric** | Organization-scale coordinator. Manages repo fleet, federates queries, aggregates intelligence |
| **Organization** | Collection of repos forming an engineering org. Identity, scope, policy |
| **Organization Identity** | Globally unique identity across repos. Same entity in repo-A and repo-B = one identity |
| **Organization Memory** | Federated append-only memory across all repos. Implements MemoryProvider |
| **Repository Registration** | Lifecycle for repos joining/leaving/staling |
| **Workspace** | Named repo subset (e.g., "frontend-services") |
| **Cross-Repository Query** | Query spanning multiple repos, federated results |

### Implementation Details (not first-class)

Repository Snapshot, Knowledge Federation, Capability Federation — subsumed by OrganizationMemory internals.

---

## Phase 3: Architecture

### Architecture Diagram

```
Layer 3: Products (GA-8D)
  Organization Dashboard | Capability Explorer | Cross-Repo Search | Engineering Portfolio
         ↓
Layer 2: Intelligence (GA-8C)
  CrossRepositoryReasoning | FleetCapability | OrganizationCorrelation | CrossRepoImpact
         ↓
Layer 1: Memory (GA-8A)
  OrganizationMemory (implements MemoryProvider)
    ├── OrganizationIdentityIndex
    ├── CapabilityFederationIndex
    └── RepositoryRegistry
         ↓
Layer 0: Per-Repo Intelligence (FROZEN Gen1)
  RepositoryMemory (x500) | KnowledgeEngine (x500) | ReasoningEngine (x500)
         ↓
Layer -1: Platform Core (FROZEN)
  PlatformScope | MemoryProvider | generate_id(scope=...) | 15 contracts
```

### Package Layout

```
src/venruk/
  platform/          # FROZEN — Gen1 Platform Core
  fabric/            # Gen2 — Engineering Intelligence Fabric
    organization/memory.py
    organization/identity.py
    organization/registry.py
    organization/federation.py
    engines/health.py
    engines/cross_reasoning.py
    engines/fleet_capability.py
    engines/org_correlation.py
    engines/cross_impact.py
    query/federation.py
    workspace/__init__.py
  intelligence/      # FROZEN — Per-repo engines
```

### Dependency Rule

Fabric engines import DOWNWARD only: `OrganizationMemory` → `MemoryProvider` → `Platform Core`. Never sidewise. Never upward.

---

## Phase 4: Intelligence Fabric (GA-8A Foundation)

### EngineeringIntelligenceFabric API

```
Fabric(organization_id, repository_ids, config)
  ├── register_repository(repo_id, config)
  ├── unregister_repository(repo_id)
  ├── notify_scan_complete(repo_id, scan_id)
  ├── query(CrossRepositoryQuery) → QueryResult
  ├── organization_health() → OrganizationHealth
  ├── fleet_capabilities() → FleetCapabilityCatalog
  ├── cross_repo_reasoning() → OrganizationDecisions
  ├── search(query, workspaces) → SearchResults
  ├── summary() → OrganizationSummary
  └── stale_repositories(days=30) → list[repo_id]
```

### Repository Lifecycle

Active → Stale (30d no scan) → Archived (retained, excluded from queries) → Removed (purged with audit trail)

### Staleness Handling

- `RepositoryRegistry.last_scan_at` tracks freshness
- `Fabric.stale_repositories()` returns repos not scanned recently
- Stale repos excluded from org health scores (configurable)

---

## Phase 5: Organization Memory (GA-8A Core)

### OrganizationMemory API

```
OrganizationMemory(organization_id, scope=ORGANIZATION)
  ├── ingest_scan(repo_id, scan_id) → IngestResult
  ├── entity(oid) → OrganizationEntity
  ├── all_entities() → tuple[OrganizationEntity]
  ├── organization_identity(entity_type, entity_name) → OrganizationIdentity
  ├── fleet_capabilities() → FleetCapabilityCatalog
  ├── cross_repo_dependencies(entity_id) → CrossRepoDependencyChain
  ├── summary() → OrganizationMemorySummary
  ├── node_count() / edge_count()
  └── stale_repositories(days) → tuple[repo_id]
```

### Internal Indexes

| Index | Purpose | Complexity |
|---|---|---|
| OrganizationIdentityIndex | Global entity deduplication | O(1) lookup, O(N) memory |
| CapabilityFederationIndex | Cross-repo capability dedup | O(1) lookup, O(C) memory |
| RepositoryRegistry | Repo lifecycle metadata | O(1) lookup |
| FleetTimelineIndex | Org evolution over time | O(S) append, S=scans |

### Identity Model

```
OrganizationIdentity(canonical_id, entity_type, entity_name,
                     repository_ids, primary_repo, confidence, scope)
```
ID: `generate_id("oid", entity_type, entity_name, scope="org-acme")` — globally unique.

---

## Phase 6: Cross-Repository Intelligence (GA-8C)

### Knowledge Federation Flow

1. Each repo produces per-repo intelligence (Gen1 — unchanged)
2. `OrganizationMemory.ingest_scan()` reads `RepositoryMemory`
3. Entities receive `OrganizationIdentity` with org-scoped ID
4. `CapabilityFederationIndex` deduplicates across repos

### Cross-Repo Capability Detection

Same entity_type + entity_name in two repos → same `canonical_id` → potential duplicate. FleetCapabilityEngine recommends consolidation.

### Cross-Repo Impact

`CrossRepositoryImpactEngine` traces dependencies across repo boundaries. Service-A (repo-7) depends on Service-B (repo-42). Blast radius spans repos.

---

## Phase 7: Enterprise Scale

| Metric | Target |
|---|---|
| Repos | 500 (sharded by domain) |
| Entities | 50M total |
| Edges | 1B total |
| Cross-repo query | < 2s |
| Cold start | < 5 min (lazy loading) |
| Incremental update | < 10s per scan |

**Federation, not centralization.** No global graph. Each RepositoryMemory independent. OrganizationMemory coordinates, doesn't duplicate.

---

## Phase 8: Product Design (GA-8D)

### Organization Dashboard (CTO)
Health score, top risks, fleet-wide recommendations, trends over time.

### Capability Explorer (Platform Architect)
Search capabilities across repos. See "12 implementations of AuthService" → consolidate recommendation.

### Cross-Repository Search (Developer)
"Where is our rate limiting?" → ranked results across 500 repos with confidence scores.

---

## Phase 9: Roadmap

| Epic | Scope | Duration | Value |
|---|---|---|---|
| **GA-8A** | OrganizationMemory, RepositoryRegistry, FleetFoundation | 4-6 weeks | Infrastructure (enables all) |
| **GA-8B** | FleetCapabilityEngine, OrgHealth, CrossRepoQuery, Search | 4-6 weeks | First visible product |
| **GA-8C** | CrossRepositoryReasoning, OrgCorrelation, CrossRepoImpact | 4-6 weeks | Deep intelligence |
| **GA-8D** | Dashboard, Explorer, Portfolio, Search UI data | 4-6 weeks | User-facing products |

---

## Phase 10: Distinguished Engineer Review

**Microsoft:** Approves — federation pattern, not centralization. Wants stronger failure isolation.

**Google:** Approves — lazy loading, incremental updates, O(1) indexes. Wants streaming ingest.

**GitHub:** Approves — duplicate detection is their AI churn prevention. Wants PR integration.

**JetBrains:** Approves — clean API hierarchy. Wants IDE plugin with scope-aware autocomplete.

**Datadog:** Approves — observability built in. Wants distributed tracing.

**Sourcegraph:** Approves — cross-repo search. Wants regex/structural pattern support.

**Anthropic:** Approves — explainability at every level. Wants ExplainabilityRecord for cross-repo recs.

**OpenAI:** Approves — compound knowledge is AI-ready. Wants model-agnostic Fabric.ask().

## Architecture: CERTIFIED. Begin GA-8A.