# V1 Release Readiness Review

**Reviewer:** Principal Architect
**Date:** 2026-06-23
**Baseline:** 2684 tests passing, 0 failures
**Completed Phases:** P0.1, P0.2, P0.3, P0.4, P0.5a, P0.5b, P0.6a, P0.6b, P0.7, P1.1a, P1.1b, P1.1c, P1.4, P1.4a

---

## Assessment Summary

The core intelligence pipeline is architecturally sound and well-tested. The stabilization work has eliminated every Critical and most High-severity issues from the original roadmap. The remaining gap to V1 is operational polish, schema hardening, and CLI consistency — not architectural correctness.

**Verdict: Conditionally Release-Ready.** Three items are V1 BLOCKERS; the remainder can ship with known limitations or be deferred.

---

## Findings

| # | Priority | Area | Finding | Risk | Recommendation |
|---|----------|------|---------|------|----------------|
| 1 | **V1 BLOCKER** | CLI / Architecture | `cli/commands/scan.py` still uses `Orchestrator` (wrapper), which is fine — but the same scan command constructs `AIReviewer`, `ArchitectureReviewer`, and `FixEngine` with hardcoded provider selection that ignores config, has no error boundary, and mutates `result.findings` post-scan by appending AI explanations into `finding.description`. This **breaks the immutable-post-pipeline contract** established in P0.1. | `finding.description` mutated after ScanResult construction; SARIF, JSON, and dashboard consumers receive modified text depending on whether `--explain` was passed. Non-deterministic output. | Move AI explanation into a separate metadata key (`finding.metadata["ai_explanation"]`) or run before ScanResult finalization. Alternatively, gate this path behind a deprecation notice and document as "augments display only, not stored." |
| 2 | **V1 BLOCKER** | Schema / Reports | `ScanResult.to_dict()` does NOT include `metadata`. The JSON report uses `result.to_dict()` which serializes findings, scores, and timing — but omits the entire `metadata` dict (reachability, ownership, risk_attribution, risk_attribution_v2, pipeline summaries). V2 intelligence is computed, surfaced in `ScanResult.metadata`, but **never reaches the JSON report output.** | All P1.1 intelligence work is invisible to consumers who use the JSON report. CI integrations, dashboards, and API consumers that read the report file receive no V2 intelligence. | Add `"metadata": self.metadata` to `ScanResult.to_dict()`. Add a characterization test that `to_dict()` output includes all P1.1 keys. |
| 3 | **V1 BLOCKER** | Schema / Reports | `ScanResult.to_dict()` does NOT include `scanners_run`. The list of scanners that participated in the scan is lost in the JSON report, making it impossible for consumers to distinguish "zero findings because no scanners ran" from "zero findings because code is clean." | CI gates and dashboards cannot verify scanner coverage. | Add `"scanners_run": self.scanners_run` to `ScanResult.to_dict()`. |
| 4 | **V1 SHOULD FIX** | CLI Consistency | 7 CLI commands (`scan`, `ci`, `owner`, `fix`, `watch`, `graph`, `tech_debt`) construct `Orchestrator()` directly. While `Orchestrator` delegates to `ScanService`, these commands cannot access `service.last_context` (attack paths, reachability, ownership build result) because the `Orchestrator` wrapper does not expose it. | `owner`, `fix`, and `tech_debt` commands operate on stale or incomplete intelligence data; `context.attack_paths` is unreachable from these commands. | Migrate remaining CLI commands from `Orchestrator` to `ScanService` directly. Priority: `ci` > `owner` > `fix` > `watch` > `tech_debt` > `graph`. |
| 5 | **V1 SHOULD FIX** | Schema Versioning | JSON report output has no top-level `schema_version` field. The SARIF report has no `codecto:schemaVersion` property. The finding cache (`CacheManager`) has no schema version. Consumers cannot detect format changes or invalidate stale data. | Schema evolution will break backward compatibility silently. Cache corruption on upgrade path. | Add `"schema_version": "scan_result.v1"` to `ScanResult.to_dict()`, `codecto:schemaVersion` to SARIF `run.properties`, and `_schema_version` to cache format with mismatch invalidation. (Originally P1.3 from roadmap.) |
| 6 | **V1 SHOULD FIX** | Dashboard | `DBScan` model stores only `id`, `project_name`, `timestamp`, `duration_seconds`, `files_scanned`, `lines_scanned`. It does not persist `scan_started_at`, `scan_completed_at`, `scan_mode`, `scanners_run`, `metadata`, or `grade`. Dashboard consumers receive severely incomplete scan history. | Dashboard queries cannot filter by scan mode, cannot show intelligence summaries, and cannot render lifecycle timestamps. | Add columns for at minimum: `scan_mode`, `grade`, `scan_started_at`, `scan_completed_at`. Full `metadata` JSON column is desirable but optional for V1. |
| 7 | **V1 SHOULD FIX** | Robustness | `ScannerStage._ensure_plugins_loaded()` has a bare `except Exception: pass` (line 89). If `load_plugins()` raises, the error is silently swallowed and the fallback to builtins proceeds without logging the original failure. | Plugin load failures (broken entry points, import errors in third-party scanners) are invisible to operators. | Log the exception before falling through to the builtin fallback. |
| 8 | **V1 SHOULD FIX** | API Stability | `_build_reachability_summary`, `_build_pipeline_summary`, `_build_risk_attribution_v2_summary`, `_build_ownership_summary` in `scan_service.py` use `Any` type annotations for all parameters because no import of the concrete types exists at the top level. | Type-checking tools (mypy, pyright) cannot validate these functions. Refactoring regressions will not be caught at lint time. | Add proper `TYPE_CHECKING` imports for `ReachabilityReport`, `BuildSummary`, `RiskAttributionReport`. |
| 9 | **V1 SHOULD FIX** | Observability | `ScanService.scan()` logs `graph.graph.number_of_nodes()` (line 467) unconditionally. If `context.graph` is None (e.g., all stages skipped), this will raise `AttributeError`. | Crash in edge-case scans where the graph stage fails. | Guard with `if graph is not None:` or use `context.graph_stats`. |
| 10 | **V1 SHOULD FIX** | Performance | Legacy `RiskAttributionEngine(graph).calculate_risk(all_findings)` (line 421 of `scan_service.py`) runs on **all findings** (scanner + tech-debt) post-pipeline, duplicating work that `RiskStage.calculate_risk_report()` already performed for scanner findings. This is the legacy key; it exists for backward compat. | ~2x risk-calculation work for scanner findings (once in RiskStage, once in ScanService). For repositories with many findings, this adds measurable latency. | Document as known tech debt. The legacy `calculate_risk()` method is simple aggregation (no graph traversal) so the impact is bounded. Acceptable for V1 with documentation. |
| 11 | **V1.1** | Deprecation | `PipelineContext.raw_findings` property alias still exists. It writes through to `findings` with no deprecation warning. | New contributors may use the wrong property, creating confusion about the canonical access pattern. | Add `warnings.warn()` on access; remove in V1.1. (P1.5 from roadmap.) |
| 12 | **V1.1** | Naming | `AiFixAgent` (writes files, LLM-powered) vs `FixAgentBuilder` (read-only, deterministic) share the "fix agent" conceptual name with opposite safety properties. | Contributor confusion. One is safe to call in CI; the other modifies the filesystem. | Rename `AiFixAgent` → `LlmPatchAgent` in V1.1. (P2.1 from roadmap.) |
| 13 | **V1.1** | Module Location | `intelligence/fix_validation.py` (formerly `validation.py`) writes to the filesystem (runs `Orchestrator`, creates patches). It lives beside read-only intelligence modules. | Violates the read-only invariant of the `intelligence/` package. | Move to `fixes/fix_validation.py`. (P2.2 from roadmap.) |
| 14 | **V1.1** | Documentation | Stale "future: EnrichmentStage" / "Phase 2 stages TBD" comments in `orchestrator.py`, `scan_service.py`, and multiple stage docstrings reference work that has been completed. | Misleading to new contributors. | Bulk comment cleanup pass. (P1.6 from roadmap.) |
| 15 | **V1.1** | CLI | `cli/commands/scan.py` imports `from codecto.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider` at module top level. If these providers have heavy dependencies (API client libraries), they slow CLI startup even for non-AI scans. | ~100-300ms CLI startup penalty on every invocation. | Lazy-import inside the `--explain` / `--ai-arch` code paths. |
| 16 | **V2** | Architecture | `ScanService.scan()` still has post-pipeline inline logic for TechDebtPredictor, OwnershipEngine (delta pass), legacy RiskAttribution, and scoring. Future `ReportingStage` / `ScoringStage` pipeline extraction would reduce this to a thin pipeline executor. | Method is ~200 lines; future stage additions require modifying the monolithic method. Acceptable for V1 but limits extensibility. | Extract post-pipeline stages in V2. |
| 17 | **V2** | Scalability | `ReachabilityAnalyzer` and `AttackPathBuilder` operate in-memory via NetworkX. For repositories with >100K LoC producing >5000 graph nodes, memory usage and traversal time may become significant. | Large monorepo scans may hit multi-second RiskStage latency. | Profile on real large repos; consider lazy graph loading or incremental analysis in V2. |
| 18 | **V2** | Dashboard | `db.py` creates a module-level `engine = create_engine(...)` with `load_dotenv()` at import time. Any import of the dashboard models triggers filesystem and environment I/O. | Import side effects; test pollution; CI environments fail if `.codecto/` directory cannot be created. | Defer engine creation to explicit `init_db()` or factory function. |

---

## Summary by Classification

| Classification | Count | Scope |
|---|---|---|
| **V1 BLOCKER** | 3 | `ScanResult.to_dict()` missing `metadata` + `scanners_run`; post-scan `finding.description` mutation |
| **V1 SHOULD FIX** | 7 | Schema versioning, CLI migration, dashboard model, silent exception, type annotations, graph null guard, legacy risk calc documentation |
| **V1.1** | 5 | Naming, deprecation warnings, module relocation, stale docs, lazy imports |
| **V2** | 3 | Pipeline extraction, graph scalability, import side effects |

---

## Go / No-Go Recommendation

**Conditional GO** — fix the 3 blockers (estimated: 2-4 hours total), then V1 is releasable.

The blockers are:

1. **Add `metadata` and `scanners_run` to `ScanResult.to_dict()`** — 15 minutes.
2. **Either gate `--explain` / `--ai-arch` behind a post-report augmentation disclaimer**, or move the mutation before `ScanResult` construction — 1 hour.

After those three fixes, the remaining SHOULD FIX items improve operational quality but do not compromise correctness or safety for initial release.

---

## Recommended Immediate Action (Pre-V1 Tag)

```text
Priority 1 (BLOCKER fixes):
  B1  Add "metadata" and "scanners_run" to ScanResult.to_dict()
  B2  Isolate --explain/--ai-arch description mutation from ScanResult

Priority 2 (SHOULD FIX, same sprint):
  S5  Add schema_version to JSON/SARIF/cache
  S7  Log exception in ScannerStage._ensure_plugins_loaded()
  S9  Guard graph telemetry against None graph

Priority 3 (SHOULD FIX, can follow immediately):
  S4  Migrate CI CLI from Orchestrator to ScanService
  S6  Extend DBScan model with scan_mode/grade
  S8  Add TYPE_CHECKING imports to scan_service.py helpers
```

---

*End of review.*
