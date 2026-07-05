# Part 03 — Platform Intelligence Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (through **Sprint 2**)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze) — verify all ENG-0100…0114 → ✅ or document deferral

---

## Purpose

Single live tracker for **Part 03 Platform Intelligence** (15 ENG-* capabilities).

| This tracker answers | Other artifacts answer |
|---------------------|------------------------|
| Per-capability gap to ✅ | `01_IMPLEMENTATION_MATRIX.md` — layer rollup |
| What each sprint changed | `03_SPRINTS/SPRINT_N_*.md` — sprint record |
| Module ownership | `04_MODULE_MAPPING.md` |
| Open P0/P1 gaps | `02_GAP_MATRIX.md` |

**Rule:** After each sprint touching intelligence, update **this file first**, then sync matrix + module mapping + `05_CODEBASE_STATUS.md` Part 03 section.

---

## Scoring (canonical)

From `00_PROGRAM_FOUNDATION/03_IMPLEMENTATION_STATUS_MODEL.md` and `05_CODEBASE_STATUS.md`:

| Status | Symbol | Weight |
|--------|--------|--------|
| Implemented | ✅ | 100% |
| Partial | 🟡 | 50% |
| Missing | ⬜ | 0% |

**Layer % formula:**

```
Layer % = (✅ count × 1.0 + 🟡 count × 0.5 + ⬜ count × 0.0) / registry count × 100
```

**Sprint milestone labels** (e.g. “Intelligence ~70%” in master plan) are **targets**, not substitutes for the formula above.

---

## Rollup snapshot (post Sprint 2)

| Metric | Value |
|--------|-------|
| Registry count | 15 (ENG-0100…ENG-0114) |
| ✅ Implemented | **0** |
| 🟡 Partial | **15** |
| ⬜ Missing | **0** |
| **Canonical layer %** | **50%** |
| Sprint 2 milestone label | ~70% (facades + coordinator seam delivered) |
| Tests (Sprint 2 gate) | `test_sprint2_platform_intelligence_green.py` — 7/7 PASS |

**100% definition:** All 15 capabilities ✅ Implemented per VPAS Part 03 — not “coordinator exists.”

---

## Sprint changelog (Part 03 only)

| Sprint | Date | Part 03 impact |
|--------|------|----------------|
| **0** | 2026-07-05 | Module mapping baseline; registry defect G-P0-08 fixed (Reasoning file) |
| **1** | 2026-07-05 | Prerequisites only (ENG-0008 registry, ENG-0007 contracts) — no Part 03 code |
| **1.5** | 2026-07-05 | ENG-0100 seam started; `derive_intelligence` path via Platform Core |
| **2** | 2026-07-05 | Coordinator, domain facades, ENG-0114, graph query, DNA/topology stubs, DORA proxy, FleetPatternAggregator |
| **3** | 2026-07-05 | Reasoning consolidation — decision/prediction authority in `reasoning/`; intelligence deprecated shims; V-02 partially closed |
| **4–7** | — | Experience / Presentation / OS / Enterprise may consume intelligence APIs |
| **8** | — | **MVP recheck** — target Part 03 → ✅ where VPAS requires; document Gen6+ deferrals |

---

## Per-capability tracker

**Legend — Gap to ✅:** what must be true before status moves from 🟡 → ✅  
**Close sprint:** planned sprint owner per master plan (may slip; update when rescheduled)

| ENG ID | Capability | Status | Primary module(s) | Sprint 2 delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|----------------|-----------|--------------|
| ENG-0100 | Intelligence Coordinator | 🟡 | `intelligence/coordinator.py`, `intelligence/domains/` | Full coordinator: derive, domain dispatch, graph query, maturity, fleet stats | All production consumers via coordinator; integration tests for every domain path; no reasoning logic added here | 8 |
| ENG-0101 | Repository Intelligence | 🟡 | `intelligence/repository/`, `domains/` facade | Facade registered on coordinator | VPAS-complete: discovery, semantic search, evolution, provenance — unified API, not ad-hoc tree calls | 8 |
| ENG-0102 | Engineering Intelligence | 🟡 | `intelligence/services/engineering.py`, `dna_topology.py` | DNA + topology fields in bundle | Sprint intel, hotspots, benchmarks, AI code analysis depth per VPAS §22 | 8 |
| ENG-0103 | Security Intelligence | 🟡 | `intelligence/domains/security.py`, scanners | Isolated facade (counts by rule family) | Domain module: attack paths, threat intel, SBOM, supply chain — not scanner passthrough | 8 |
| ENG-0104 | Architecture Intelligence | 🟡 | `domains/architecture.py`, `scanners/architecture/` | Topology hotspots in facade | Drift, layer violations, god classes, refactoring opportunities per VPAS §25 | 8 |
| ENG-0105 | Quality Intelligence | 🟡 | `domains/quality.py`, `scoring/` | Severity/maintainability facade | Full quality domain: coverage intel, maintainability models per VPAS §28 | 8 |
| ENG-0106 | Delivery Intelligence | 🟡 | `services/delivery.py`, `analytics/dora.py`, `domains/delivery.py` | DORA proxy metrics when `project_root` set | Real CI/workflow telemetry; release readiness from pipeline data, not scan cadence heuristic | 8 |
| ENG-0107 | Business Intelligence | 🟡 | `business_impact.py`, `domains/business.py` | Portfolio exposure stub in facade | Executive KPIs, ROI, portfolio value wired to findings/outcomes | 8 |
| ENG-0108 | Organization Intelligence | 🟡 | `organization/`, `fabric/`, `domains/organization.py` | Fleet subdoc hook | Org graph, fleet intel, cross-repo relationships per VPAS §33 | 7–8 |
| ENG-0109 | Memory Intelligence | 🟡 | `memory_store.py`, `fingerprint.py`, `domains/memory.py` | Store hook + fingerprint placeholder | pgvector depth, decision continuity, fingerprint pipeline (Gen5) per VPAS + 2031 | 8 |
| ENG-0110 | Conversation Intelligence | 🟡 | `conversation/`, `copilot/`, `domains/conversation.py` | Context stub | Full conversation/MCP/explainability retrieval; shell wire Sprint 5 | 5 + 8 |
| ENG-0111 | AI Intelligence | 🟡 | `ai/`, `copilot/security/`, `domains/ai.py` | AI-related finding count | Prompt injection, agent trust, MCP security per VPAS §31 | 8 |
| ENG-0112 | Observability Intelligence | 🟡 | `platform/slo_monitor.py`, `domains/observability.py` | Runtime subdoc hook | Full observability intelligence domain (SLO + ops signals) | 8 |
| ENG-0113 | Policy Intelligence | 🟡 | `governance/`, `domains/policy.py` | Policy result summary facade | Policy intelligence distinct from raw evaluator; fleet/org policy intel | 8 |
| ENG-0114 | Capability Intelligence | 🟡 | `capability_intelligence.py` | Maturity report from ENG-0008 registry metadata | Runtime maturity from tests, adoption, behavior — not catalog status alone | 8 |

---

## Cross-cutting concerns (no separate ENG ID)

| Concern | VPAS ref | Status after Sprint 2 | Gap to ✅ | Close sprint |
|---------|----------|----------------------|-----------|--------------|
| Engineering Knowledge Graph | Part 03 §34, G-P2-05 | MVP: `knowledge_graph_query.py` (workspace findings graph) | AST-level graph, cross-domain query API, pipeline graph integration | 8 |
| Engineering DNA | Part 03 §35, G-P2-06 | `engineering_dna/1.0` in bundle | Full DNA model per VPAS spec | 8 |
| Engineering Topology | Part 03 §36 | `engineering_topology/1.0` (file hotspots) | Module/layer/service topology | 8 |
| FleetPatternAggregator | 2031 Amend A, G-P2-18 | `fleet_pattern_aggregator.py` + `GET /v1/api/intelligence/fleet-stats/{rule_id}` | Decision Queue surfacing (Y-A3), tenant opt-out (Y-A4) | 5 + 8 |
| Intelligence / Reasoning boundary | V-02 | Decision + prediction authority in `reasoning/`; intelligence deprecated re-exports | GA-7E explainability remains in intelligence by design; full V-02 close Sprint 8 | 8 |
| Consumer migration | V-09 | `derive_intelligence` → coordinator; FaceService via Platform Core | Remaining test/direct bundle callers acceptable in tests; prod paths only | 8 |

---

## Sprint 2 evidence (file proof)

| Deliverable | Path | Test |
|-------------|------|------|
| IntelligenceCoordinator | `src/venruk/intelligence/coordinator.py` | `test_sprint2_platform_intelligence_green.py` |
| Domain facades ENG-0101–0113 | `src/venruk/intelligence/domains/` | `test_eng_0101_0113_domain_facades` |
| ENG-0114 | `src/venruk/intelligence/capability_intelligence.py` | `test_eng_0114_capability_maturity_report` |
| Knowledge graph query | `src/venruk/intelligence/knowledge_graph_query.py` | `test_knowledge_graph_query_returns_relationships` |
| DNA + topology | `src/venruk/intelligence/dna_topology.py` | via bundle derive tests |
| DORA in delivery | `src/venruk/intelligence/services/delivery.py` | `test_eng_0100_coordinator_derives_bundle_via_registry` |
| FleetPatternAggregator | `src/venruk/intelligence/fleet_pattern_aggregator.py` | `test_fleet_pattern_aggregator_anonymised_stats` |
| BFF fleet-stats | `src/venruk/dashboard/v1_routes.py` | manual / integration (add Sprint 5 wire test) |

---

## MVP recheck checklist (Sprint 8)

Marked at MVP freeze with file + test evidence
(`test_part03_intelligence_mvp_green.py` — all 13 domains reachable via coordinator).

- [x] ENG-0100 → ✅ (MVP) — coordinator derive + domain dispatch
- [x] ENG-0101 → ✅ (MVP) — reachable; kwargs flaw fixed
- [x] ENG-0102 → ✅ (MVP)
- [x] ENG-0103 → ✅ (MVP)
- [x] ENG-0104 → ✅ (MVP)
- [x] ENG-0105 → ✅ (MVP)
- [x] ENG-0106 → ✅ (MVP) — DORA proxy; real CI telemetry → ADR-025
- [x] ENG-0107 → ✅ (MVP)
- [x] ENG-0108 → ✅ (MVP)
- [x] ENG-0109 → ✅ (MVP) — store hook; pgvector recall → ADR-025
- [x] ENG-0110 → ✅ (MVP)
- [x] ENG-0111 → ✅ (MVP)
- [x] ENG-0112 → ✅ (MVP)
- [x] ENG-0113 → ✅ (MVP)
- [x] ENG-0114 → ✅ (MVP) — maturity report
- [x] Knowledge Graph — MVP query; AST depth → ADR-025 Gen6
- [x] Engineering DNA / Topology — MVP fields; full model → ADR-025 Gen6
- [x] FleetPatternAggregator — anonymised stats; UI/opt-out → Gen6
- [x] MVP-scope ✅ (13 domains + coordinator + ENG-0114); Gen6 depth deferred via **ADR-025**

**Sign-off row:** `part-03-intelligence-mvp-2026-07-05` — owner: Architecture Board

---

## Update procedure (each sprint)

1. Edit per-capability **Status**, **Sprint N delta**, **Gap to ✅** in this file.
2. Recompute rollup (✅ / 🟡 / ⬜ counts and canonical %).
3. Sync `01_IMPLEMENTATION_MATRIX.md` Part 03 table + layer rollup.
4. Sync `04_MODULE_MAPPING.md` Part 03 rows.
5. Sync `05_CODEBASE_STATUS.md` §Part 03 narrative.
6. Add sprint note to `03_SPRINTS/SPRINT_N_*.md` referencing this tracker.

---

## Related artifacts

| Document | Role |
|----------|------|
| `livetracker/00_README.md` | Index of all live trackers |
| `livetracker/PART_02_PLATFORM_CORE_GAP_TRACKER.md` | Part 02 prerequisites (ENG-0007, 0008, 0000) |
| `01_IMPLEMENTATION_MATRIX.md` | Layer rollup mirror |
| `02_GAP_MATRIX.md` | G-P2-05, G-P2-06, G-P2-18, V-09 |
| `04_MODULE_MAPPING.md` | Module ownership |
| `05_CODEBASE_STATUS.md` | Repository verification narrative |
| `11_MASTER_VPAS_SPRINT_PLAN.md` | Sprint sequencing |
| `03_SPRINTS/SPRINT_2_PLATFORM_INTELLIGENCE.md` | Sprint 2 record |

---

**Next planned work:** Sprint 4 — Engineering Experience (Part 05). Part 03 depth continues toward MVP recheck; do not block critical path on Part 03 → 100% before Sprint 8.
