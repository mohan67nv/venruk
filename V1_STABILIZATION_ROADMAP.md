# CodeCTO V1 Stabilization Roadmap

Date: 2026-06-22

Scope: Convert CodeCTO from an intelligence prototype into a production-ready V1 after completion of C2.x through F2 (Callable Identity, Reachability, Attack Paths, RiskStage, Ownership Graph, Risk Attribution, Copilot Context, Fix Agent, Validation Pipeline).

Current baseline:

- 2433+ passing tests
- Deterministic intelligence backbone complete
- Legacy compatibility layers still active in ScanService, CLI, and several intelligence modules

Goal: Stabilization, correctness, production readiness, architectural cleanup, and removal of legacy paths. No new product features.

Related document: [V1_PRODUCTION_READINESS_REVIEW.md](./V1_PRODUCTION_READINESS_REVIEW.md)

---

## Executive Summary

The intelligence backbone is complete and well-tested at the unit/contract level. V1 is blocked not by missing intelligence modules, but by:

1. **Dual authority** — legacy reachability and attack-path logic still runs after RiskStage and mutates findings.
2. **Naming collisions** — two unrelated `ValidationPipeline` / `ValidationResult` implementations coexist.
3. **Legacy engines still wired** — pre-V2 `ReachabilityEngine`, `ExploitabilityEngine`, and `KnowledgeGraph.find_attack_paths()` remain in active call paths.
4. **Scope and performance gaps** — whole-repo AST graph build, unbounded path enumeration, and unmemoized git subprocesses.
5. **Surface drift** — V2 intelligence outputs are not exposed consistently through `ScanResult`, JSON, SARIF, or CLI.

This roadmap sequences stabilization work into P0 (must fix before V1), P1 (should fix before V1), and P2 (cleanup and boundary hardening).

---

## Audit Findings Summary

| # | Category | Issue | Severity |
|---|----------|-------|----------|
| 1 | Correctness | ScanService mutates `finding.severity` after RiskStage | Critical |
| 2 | Correctness | ScanService calls `graph.find_attack_paths()` with unbounded `all_simple_paths` | Critical |
| 3 | Naming | `ValidationPipeline` / `ValidationResult` defined in both `validation.py` and `validation_pipeline.py` | Critical |
| 4 | Legacy | Pre-V2 `ReachabilityEngine` still imported in three places | High |
| 5 | Legacy | `ExploitabilityEngine` wired into AI validation path | High |
| 6 | Legacy | `KnowledgeGraph.find_attack_paths()` and `build_from_scan()` still active | High |
| 7 | CLI drift | `cli/commands/attack_path.py` uses old `ReachabilityEngine` | High |
| 8 | CLI drift | `cli/commands/graph.py` bypasses ScanService/GraphStage | High |
| 9 | Performance | `PythonGraphBuilder.build()` walks entire repo, ignoring scan scope | High |
| 10 | Performance | `OwnershipEngine` git subprocesses not memoized per file | High |
| 11 | Correctness | Spurious `ScanResult()` allocation for timestamp | Medium |
| 12 | Reliability | Old `validation.py` patches files and monkeypatches Orchestrator | Medium |
| 13 | Boundary | `AiFixAgent` (file-writing) vs `FixAgentBuilder` (read-only F1) naming collision | Medium |
| 14 | Observability | Per-stage timings/errors not on ScanResult | Medium |
| 15 | Schema | JSON/SARIF/cache lack version identifiers | Medium |
| 16 | Deprecation | `PipelineContext.raw_findings` alias still present | Low |
| 17 | Docs | Stale "future phase" comments throughout codebase | Low |

---

## Phase Plan

### P0.1 — Remove Legacy Reachability Authority from ScanService

| Field | Value |
|-------|-------|
| **Severity** | Critical |
| **Architectural impact** | Eliminates second reachability system that post-processes findings after RiskStage and mutates severity, undermining deterministic pipeline authority |
| **Root cause** | `ScanService.scan()` step 6 calls `graph.find_attack_paths()` on hardcoded entry point and downgrades severity for "unreachable" findings |
| **Files affected** | `src/codecto/app/scan_service.py` (lines ~239–259) |
| **Estimated complexity** | 1 day |
| **Regression risk** | Low |
| **Gate** | Must Fix Before V1 |

**Action:** Delete step 6 legacy block. RiskStage already populates `context.reachability_report` and `context.attack_paths`. Optionally log summary from context instead.

**Test strategy:**

- Assert no finding severity mutation post-pipeline in `tests/unit/app/test_scan_service.py`
- Full regression suite

---

### P0.2 — Disambiguate ValidationPipeline / ValidationResult Name Collision

| Field | Value |
|-------|-------|
| **Severity** | Critical |
| **Architectural impact** | Two unrelated classes share identical names; import confusion and shadowing risk |
| **Root cause** | `intelligence/validation.py` (file-writing fix validation) vs `intelligence/validation_pipeline.py` (F2 read-only scan comparison) |
| **Files affected** | `src/codecto/intelligence/validation.py`, `src/codecto/intelligence/fixer.py`, `src/codecto/fixes/github_pr.py` |
| **Estimated complexity** | 2 hours |
| **Regression risk** | Low |
| **Gate** | Must Fix Before V1 |

**Action:**

1. Rename old `ValidationPipeline` → `FixValidationPipeline`
2. Rename old `ValidationResult` → `FixValidationResult`
3. Update all import sites

**Test strategy:**

- Verify both modules import cleanly with distinct names
- Existing fix/validation tests pass

---

### P0.3 — Retire Legacy ReachabilityEngine Call Sites

| Field | Value |
|-------|-------|
| **Severity** | High |
| **Architectural impact** | Pre-V2 engine uses `nx.has_path` + unbounded `nx.all_simple_paths`; contradicts ReachabilityAnalyzer V2 |
| **Files affected** | `src/codecto/intelligence/reachability.py`, `src/codecto/cli/commands/attack_path.py`, `src/codecto/intelligence/finding_validation.py`, `src/codecto/app/scan_service.py` |
| **Estimated complexity** | 2 days |
| **Regression risk** | Medium |
| **Gate** | Must Fix Before V1 |

**Call sites to replace:**

| File | Current | Replacement |
|------|---------|-------------|
| `cli/commands/attack_path.py` | `ReachabilityEngine(graph)` | `context.attack_paths` from ScanService |
| `finding_validation.py` | Injected `ReachabilityEngine` | Optional `ReachabilityReport` from context |
| `scan_service.py` `_run_validation_pipeline` | `ReachabilityEngine(graph)` | Pass `context.reachability_report` |

**Action:** Deprecate `intelligence/reachability.py` with module-level warning after migration.

**Test strategy:**

- Existing reachability analyzer tests remain green
- Add integration test: attack-path CLI uses V2 paths

---

### P0.4 — Cap and Deprecate KnowledgeGraph Legacy Methods

| Field | Value |
|-------|-------|
| **Severity** | High |
| **Architectural impact** | `find_attack_paths()` uses unbounded `all_simple_paths`; `build_from_scan()` creates duplicate file nodes (pre-B2 path format) |
| **Files affected** | `src/codecto/intelligence/graph.py`, `src/codecto/cli/commands/graph.py` |
| **Estimated complexity** | 1 day |
| **Regression risk** | Low (cutoff); Medium (graph CLI refactor) |
| **Gate** | Must Fix Before V1 |

**Action:**

1. Add `cutoff=15` to `all_simple_paths` in `find_attack_paths()`; log deprecation
2. Deprecate `build_from_scan()`; direct callers to GraphStage via ScanService
3. Refactor `cli/commands/graph.py` to use ScanService + `context.graph`

**Test strategy:**

- Cyclic graph completes in bounded time
- Graph CLI still exports valid JSON

---

### P0.5 — Fix Spurious ScanResult Timestamp Allocation

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **Architectural impact** | `ScanResult().timestamp` creates throwaway object; fragile if ScanResult gains required fields |
| **Files affected** | `src/codecto/app/scan_service.py` (~line 269) |
| **Estimated complexity** | 15 minutes |
| **Regression risk** | None |
| **Gate** | Should Fix Before V1 |

**Action:** Replace with `datetime.now(UTC)`.

**Test strategy:** Existing scan service tests.

---

### P0.6 — Memoize OwnershipEngine Git Subprocesses

| Field | Value |
|-------|-------|
| **Severity** | High |
| **Architectural impact** | Up to 2×N subprocess calls (git log + git blame) per scan for N findings |
| **Files affected** | `src/codecto/intelligence/ownership.py` |
| **Estimated complexity** | 2 hours |
| **Regression risk** | None (behavior-identical) |
| **Gate** | Should Fix Before V1 |

**Action:**

- `_git_history_cache: dict[str, str | None]`
- `_git_blame_cache: dict[tuple[str, int], str | None]`

**Test strategy:** Assert one git log call per unique file path across multiple findings on same file.

---

### P0.7 — Constrain PythonGraphBuilder to Manifest Scope

| Field | Value |
|-------|-------|
| **Severity** | High |
| **Architectural impact** | `os.walk(root_dir)` ignores changed-only mode, cache pruning, and manifest scope |
| **Files affected** | `src/codecto/intelligence/ast_builder.py`, `src/codecto/stages/graph.py` |
| **Estimated complexity** | 3 hours |
| **Regression risk** | Low |
| **Gate** | Should Fix Before V1 |

**Action:**

1. Add optional `source_files: list[Path] | None` to `PythonGraphBuilder.build()`
2. GraphStage passes `context.manifest.source_files` when available
3. Retain `os.walk` fallback for standalone callers

**Test strategy:** Scoped build only parses provided files; node count matches expectation.

---

### P1.1 — Surface Intelligence Outputs in ScanResult.metadata

| Field | Value |
|-------|-------|
| **Severity** | High |
| **Architectural impact** | V2 intelligence computed but not reachable via public ScanResult API |
| **Files affected** | `src/codecto/app/scan_service.py`, `src/codecto/core/models.py`, `src/codecto/reports/json_report.py` |
| **Estimated complexity** | 1 day |
| **Regression risk** | Low (additive) |
| **Gate** | Must Fix Before V1 |

**Action:** Populate `scan_metadata` with serialized:

- `reachability` ← `context.reachability_report.to_dict()`
- `attack_paths` ← `[ap.to_dict() for ap in context.attack_paths]`
- `risk_attribution_v2` ← `context.risk_attribution_report.to_dict()`
- `ownership_build` ← `context.ownership_build_result` (if serializable)

Add `schema_version: str = "scan_result.v1"` to ScanResult.

**Test strategy:** Assert keys present after scan; JSON round-trip test.

---

### P1.2 — Update attack_path CLI to V2 Intelligence

| Field | Value |
|-------|-------|
| **Severity** | High |
| **Architectural impact** | CLI users receive pre-V2 path results |
| **Files affected** | `src/codecto/cli/commands/attack_path.py` |
| **Estimated complexity** | 3 hours |
| **Regression risk** | Medium |
| **Gate** | Must Fix Before V1 |

**Action:** Use ScanService, filter `context.attack_paths` by finding_id, remove ReachabilityEngine import.

**Test strategy:** Integration test with known fixture finding.

---

### P1.3 — Add Schema Versioning to Serialized Outputs

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **Architectural impact** | Consumers cannot detect format changes or invalidate stale cache |
| **Files affected** | `src/codecto/reports/json_report.py`, `src/codecto/reports/sarif.py`, `src/codecto/core/cache.py` |
| **Estimated complexity** | 2 hours |
| **Regression risk** | Low |
| **Gate** | Should Fix Before V1 |

**Action:**

| Output | Version key |
|--------|-------------|
| JSON report | `codecto_schema_version: "scan_result.v1"` |
| SARIF | `codecto:schemaVersion: "sarif_export.v1"` in run.properties |
| Cache | `_schema_version: "cache.v1"` with mismatch → empty cache |

**Test strategy:** Version key presence; cache invalidation on mismatch.

---

### P1.4 — Add Per-Stage Observability to ScanResult

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **Architectural impact** | `context.timings` and `context.errors` never exposed to callers |
| **Files affected** | `src/codecto/app/scan_service.py`, `src/codecto/core/models.py` |
| **Estimated complexity** | 2 hours |
| **Regression risk** | None |
| **Gate** | Should Fix Before V1 |

**Action:**

- `ScanResult.pipeline_timings: dict[str, float]`
- `ScanResult.pipeline_errors: list[str]`
- Structured warning log when errors non-empty

**Test strategy:** Timings contain all stage names; errors empty on clean scan.

---

### P1.5 — Deprecate PipelineContext.raw_findings Alias

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **Architectural impact** | Deprecated setter writes through to `findings`; risks misuse |
| **Files affected** | `src/codecto/pipeline/context.py`, callers in tests |
| **Estimated complexity** | 1 hour |
| **Regression risk** | Low |
| **Gate** | Can Wait Until V1.1 (warn in V1, remove in V1.1) |

**Action:** Migrate callers to `context.findings`; add deprecation warning on property access.

---

### P1.6 — Clean Up Stale Phase Comments

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **Architectural impact** | Misleading docs for contributors |
| **Files affected** | `scan_service.py`, `graph.py`, `reachability_models.py`, `orchestrator.py`, `pipeline/__init__.py`, stage docstrings |
| **Estimated complexity** | 2 hours |
| **Regression risk** | None |
| **Gate** | Should Fix Before V1 |

**Stale references to update:**

- "future: EnrichmentStage" / "future: RiskStage" in ScanService (already implemented)
- "Phase 2 stages TBD" in Orchestrator docstring
- "ReachabilityEngine unchanged" in reachability_models.py
- GraphStage "future RiskStage" comments in graph.py module docstring

---

### P2.1 — Formalize fixer.py vs fix_agent.py Boundary

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **Architectural impact** | `AiFixAgent` writes files; `FixAgentBuilder` is read-only — opposite safety properties, same conceptual name |
| **Files affected** | `src/codecto/intelligence/fixer.py`, `src/codecto/cli/commands/fix.py`, `src/codecto/intelligence/fix_agent.py` |
| **Estimated complexity** | 1 hour |
| **Regression risk** | None |
| **Gate** | Should Fix Before V1 |

**Action:**

- Rename `AiFixAgent` → `LlmPatchAgent`
- Module docstring: file-writing layer, not intelligence analysis
- Confirm `fix_agent.py` never imports `fixer.py`

---

### P2.2 — Relocate FixValidationPipeline Out of intelligence/

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **Architectural impact** | File-writing validation pipeline must not live beside read-only intelligence modules |
| **Files affected** | `src/codecto/intelligence/validation.py` → `src/codecto/fixes/fix_validation.py`, `fixer.py`, `fixes/github_pr.py` |
| **Estimated complexity** | 2 hours |
| **Regression risk** | Low |
| **Gate** | Should Fix Before V1 |

**Action:** Move module; update imports; add guard docstring on old path if re-export needed temporarily.

**Test strategy:** `tests/unit/fixes/test_engine.py` passes; grep for old import path returns zero.

---

## Execution Sequence

```text
Week 1 — Critical correctness (P0.1 → P0.5)
  P0.1  Remove legacy severity mutation from ScanService
  P0.2  Disambiguate ValidationPipeline naming collision
  P0.4  Cap find_attack_paths; deprecate build_from_scan
  P0.5  Fix ScanResult timestamp allocation

Week 2 — Performance and legacy retirement (P0.3, P0.6, P0.7)
  P0.3  Retire legacy ReachabilityEngine call sites
  P0.6  Memoize OwnershipEngine git subprocesses
  P0.7  Constrain PythonGraphBuilder to manifest scope

Week 3 — Surface intelligence and observability (P1.1 → P1.4)
  P1.1  Surface intelligence outputs in ScanResult.metadata
  P1.2  Update attack_path CLI to V2
  P1.3  Add schema versioning to all outputs
  P1.4  Add per-stage timing and error fields to ScanResult

Week 4 — Cleanup and boundaries (P1.5, P1.6, P2.1, P2.2)
  P1.5  Deprecate raw_findings alias
  P1.6  Purge stale phase comments
  P2.1  Rename AiFixAgent → LlmPatchAgent
  P2.2  Move FixValidationPipeline to fixes/
```

---

## V1 Release Gate Checklist

Before tagging V1, all of the following must be true:

### P0 — Required

- [ ] **P0.1** No post-pipeline severity mutation in ScanService
- [ ] **P0.2** No duplicate `ValidationPipeline` / `ValidationResult` class names
- [ ] **P0.3** No active production call sites for legacy `ReachabilityEngine`
- [ ] **P0.4** `find_attack_paths` capped or removed from ScanService path; graph CLI uses ScanService

### P1 — Strongly recommended for V1

- [ ] **P0.6** Ownership git subprocess memoization
- [ ] **P0.7** GraphStage respects manifest scan scope
- [ ] **P1.1** Intelligence artifacts in `ScanResult.metadata` with schema version
- [ ] **P1.2** attack_path CLI uses V2 AttackPath records
- [ ] **P1.3** JSON/SARIF/cache schema versions
- [ ] **P1.4** Pipeline timings and errors on ScanResult
- [ ] **P1.6** Stale phase comments updated

### P2 — Can ship V1 with warnings if dashboard not GA

- [ ] **P2.1** fixer vs fix_agent naming clarified
- [ ] **P2.2** FixValidationPipeline relocated to `fixes/`
- [ ] **P1.5** raw_findings deprecation warning (removal in V1.1)

### Test gate

- [ ] Full suite passes (2433+ tests, zero regressions)
- [ ] New characterization tests for ScanService no-mutation invariant
- [ ] Fixture-repo integration test for attack-path CLI (V2)
- [ ] Cache schema version mismatch test

---

## Success Criteria

After this roadmap is complete:

1. **Single authority** — RiskStage is the only reachability and attack-path producer for scan output.
2. **Unambiguous modules** — No naming collisions between fix validation, scan validation, and fix agent layers.
3. **Scoped graph build** — AST parsing respects manifest and changed-only mode.
4. **Bounded traversal** — No unbounded `all_simple_paths` in production paths.
5. **Observable pipeline** — Timings, errors, and schema versions on every scan result.
6. **Intelligence reachable** — V2 artifacts available through ScanResult without ad hoc context access.

---

## Out of Scope (Explicit)

This roadmap does **not** include:

- New scanner rules or detection depth
- Taint/dataflow engine
- Dashboard feature development
- Multi-repo graph database
- LLM fix generation improvements
- Enterprise SSO/RBAC
- New CLI product commands beyond stabilizing existing ones

Those belong to V1.1 and V2 per [V1_PRODUCTION_READINESS_REVIEW.md](./V1_PRODUCTION_READINESS_REVIEW.md).

---

## Appendix: Key File Ownership (Target State)

| Concern | Canonical owner | Legacy to retire |
|---------|-----------------|------------------|
| Reachability verdicts | `ReachabilityAnalyzer` via `RiskStage` | `ReachabilityEngine`, ScanService step 6 |
| Attack paths | `AttackPathBuilder` via `RiskStage` | `KnowledgeGraph.find_attack_paths()`, `ReachabilityEngine.get_attack_paths()` |
| Ownership enrichment | `EnrichmentStage` + `OwnershipGraphBuilder` | `OwnershipEngine.enrich_findings(graph=...)` direct graph mutation |
| Risk attribution (rich) | `RiskStage` → `context.risk_attribution_report` | Legacy-only if `calculate_risk(all_findings)` kept for tech-debt |
| Scan validation (F2) | `intelligence/validation_pipeline.py` | — |
| Fix patch validation | `fixes/fix_validation.py` (target) | `intelligence/validation.py` |
| Fix prioritization (F1) | `intelligence/fix_agent.py` | — |
| Graph construction | `GraphStage` + `PythonGraphBuilder` | `KnowledgeGraph.build_from_scan()` |

---

*End of roadmap.*
