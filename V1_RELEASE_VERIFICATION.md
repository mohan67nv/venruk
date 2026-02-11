# V1 Release Verification — Findings Assessment

**Reviewer:** Principal Architect
**Date:** 2026-06-23
**Method:** Every finding verified against live source files and runtime execution.
**Baseline:** 2684 tests passing, 0 failures

---

## Evidence Table

| ID | Verdict | Evidence | User Impact | Correct Severity |
|----|---------|---------|-------------|-----------------|
| **B1** `metadata` missing from `to_dict()` | **Correct** | Runtime confirmed: `ScanResult.to_dict()` returns 16 keys — `metadata` is absent. `json_report.py:26` calls `result.to_dict()`. All P1.1 intelligence (reachability, ownership, risk_attribution_v2, pipeline) is computed and stored in `result.metadata` but never written to any JSON report file. `metadata` key does not appear in `models.py:419-443`. | Any consumer reading a JSON report file receives none of the V2 intelligence work. CI integrations, dashboards reading from file, and API consumers are blind to reachability/pipeline status. **All P1.1 + P1.4 + P1.4a work is effectively invisible at the report boundary.** | **V1 BLOCKER** |
| **B2** `scanners_run` missing from `to_dict()` | **Incorrect** | Runtime confirmed: `scanners_run` **IS present** in `to_dict()`. `models.py:432` explicitly includes `"scanners_run": self.scanners_run`. The original review was wrong. | None. | **Closed — Not a finding** |
| **B3** AI paths mutate findings post-scan | **Correct, but understated** | `scan.py:59`: `finding.description +=` on each HIGH/CRITICAL finding when `--explain` passed. `scan.py:83`: `result.findings.extend(arch_findings)` when `--ai-arch` passed, after scoring is already computed at `scan_service.py:474`. **`--ai-arch` is the more serious variant**: appended findings are unscored, un-enriched (no owner, no reachability verdict, no fingerprint dedup), and `result.summary.total` / `result.scores.grade` reflect neither of them. The report and the display are inconsistent. `--explain` is milder: it only corrupts `finding.description` in the serialized output. | Any `codecto scan --ai-arch` invocation produces a `ScanResult` where `result.findings` contains more entries than `result.scores.summary.total` counts. The JSON report will have findings with no ownership, no reachability, and incorrect counts. Downstream tools (CI gates, SARIF ingestion) receive inconsistent data. | **V1 BLOCKER** |
| **S1** CLIs use `Orchestrator`, can't reach `last_context` | **Partially Correct** | Confirmed: 7 CLI commands use `Orchestrator` (`scan.py:276`, `ci.py:28/84`, `owner.py:26`, `fix.py:33`, `watch.py:56`, `graph.py:24`, `tech_debt.py:19`). Confirmed: `Orchestrator` does **not** expose `last_context` (`orchestrator.py:112-113` only syncs `_manifest` and `graph`). **However**: none of the 7 Orchestrator-using commands actually need `last_context` — runtime grep confirmed zero references to `attack_paths`, `reachability_report`, or `ownership_build_result` in those files. `attack_path.py` has already been migrated and uses `ScanService` directly. The review overstated the practical consequence: the commands work correctly for what they do today. | The missing exposure of `last_context` is a future extensibility problem, not a current correctness problem. Users receive correct `ScanResult` output today. The `owner` command works correctly — it reads `result.metadata["risk_attribution"]` which is fully populated. | **V1.1** (downgraded from SHOULD FIX) |
| **S2** No schema versioning in JSON/SARIF/cache | **Correct** | Confirmed: `to_dict()` has no `schema_version` key (runtime-verified). SARIF `run.properties` (`sarif.py:99-105`) has `codecto:scanMode`, `codecto:projectName`, `codecto:overallScore`, `codecto:grade` — no schema version. `json_report.py:26-27` adds no version. Cache versioning not verified but consistent with pattern. | Without schema versioning, CI systems and downstream tools cannot detect format changes or invalidate stale cache on upgrade. This is a **silent breakage** risk on every schema evolution. | **V1 SHOULD FIX** |
| **S3** `DBScan` missing lifecycle fields | **Correct** | `db.py:9-17`: `DBScan` has only `id`, `project_name`, `timestamp`, `duration_seconds`, `files_scanned`, `lines_scanned`. Missing: `scan_mode`, `grade`, `scan_started_at`, `scan_completed_at`. `DBScore` table has `grade` but is a separate table. `scan_id="latest"` is hardcoded in dashboard `server.py:61`. `DBScan` is never actually populated — only `DBFinding` is written in the sync endpoint. | Dashboard queries against `DBScan` return an empty table. `DBScan` is imported but never written. Dashboard history functionality is entirely non-operational. The model gap is real but secondary to the fact the table is never populated at all. | **V1 SHOULD FIX** |
| **S4** Silent exception in `_ensure_plugins_loaded` | **Correct** | `scanning.py:87-90`: `except Exception: pass` — confirmed exactly. No `logger.exception()`, no `logger.warning()`, no `context.errors.append()`. If `load_plugins()` raises (e.g., broken third-party plugin entry point), the error is swallowed silently. The fallback to builtins proceeds, but the operator has no record of the failure. | Operators deploying with custom plugins will see silent scanner-count discrepancies with no log evidence. Not a crash, but a real operational blind spot. | **V1 SHOULD FIX** |
| **S5** Helper functions use `Any` without `typing` import | **Correct** | `scan_service.py` top-level imports confirmed: no `from typing import Any`, no `import typing`. `Any` is used in 10 annotation positions (`scan_service.py:77,78,79,121,123,133,147,148,183,202`). With `from __future__ import annotations` (line 40), this is **a runtime no-op** — no `NameError` at import or call time. But **mypy and pyright will fail** on these files since `Any` is unresolvable. | No runtime crash. Type checkers will flag these files entirely, blocking static analysis in CI pipelines that enforce type-check gates. | **V1 SHOULD FIX** (no runtime impact, but blocks type-check CI) |
| **S6** `graph.graph.number_of_nodes()` crashes when graph is None | **Incorrect** | `scan_service.py:326`: `graph = context.graph`. `scan_service.py:466`: `nodes=graph.graph.number_of_nodes()`. **But**: `GraphStage.run()` either (a) creates `KnowledgeGraph()` and assigns it to `context.graph`, or (b) raises an unhandled exception. `ScanPipeline.execute()` re-raises exceptions. If `GraphStage` raises, the exception propagates before line 466 is reached. `GraphStage` **never** sets `context.graph = None`. Therefore `graph` at line 466 is **always a valid `KnowledgeGraph`** in the production path. The crash path is unreachable without removing `GraphStage` from the pipeline. | No user-visible impact today. The code is defensively imprecise but not broken in production. | **V2** (downgraded — theoretical only) |
| **S7** Legacy `RiskAttributionEngine.calculate_risk()` duplicates work | **Partially Correct** | `scan_service.py:421`: `RiskAttributionEngine(graph).calculate_risk(all_findings)` confirmed. Separate from `RiskStage`'s `calculate_risk_report()`. However, `calculate_risk()` is 46 lines of simple dict aggregation — no graph traversal, no subprocess calls, no O(N²) logic. It runs on `all_findings` (scanner + tech-debt), which `RiskStage`'s report does not cover. **Active consumer**: `owner.py:37` reads `result.metadata["risk_attribution"]`. Removing it would break the owner command. | Minor redundant iteration over findings (O(N), no I/O). Not a meaningful performance problem in practice. The legacy key is actively consumed. Not safe to remove without a replacement. | **V2** (downgraded — bounded cost, active consumer) |

---

## Classification Summary

| Classification | Finding IDs | Count |
|---|---|---|
| **V1 BLOCKER** | B1, B3 | 2 |
| **Closed — Not a finding** | B2 | 1 |
| **V1 SHOULD FIX** | S2, S3, S4, S5 | 4 |
| **V1.1** | S1 | 1 |
| **V2** | S6, S7 | 2 |

---

## Which Findings Are Real

**Confirmed real:** B1, B3, S2, S3, S4, S5

B1 is the most significant: it silently discards all V2 intelligence from the report output. All P1.1, P1.4, and P1.4a work is computed correctly but never reaches the JSON report file that consumers actually read.

B3 is confirmed and **understated in the original review** — `--ai-arch` is more severe than documented because it appends unscored, un-enriched findings after `ScoreCard` is already computed, producing an internally inconsistent `ScanResult`.

## Which Findings Are Overstated or Wrong

- **B2 is incorrect**: `scanners_run` is already in `to_dict()` (`models.py:432`). Close it immediately.
- **S1 is overstated**: Orchestrator commands work correctly for their current use cases. None of the 7 commands actually use `last_context`, `attack_paths`, or `reachability_report`. Downgrade to V1.1.
- **S6 is incorrect**: The crash path is not reachable in production. `GraphStage` always assigns a valid graph or raises before line 466 is reached. Downgrade to V2.
- **S7 is overstated**: `calculate_risk()` is trivial O(N) aggregation with an active consumer in `owner.py`. Downgrade to V2.

---

## Recommended Execution Order (Pre-V1 Tag)

| Step | ID | Task | Estimated Effort |
|------|-----|------|-----------------|
| 1 | B1 | Add `"metadata": self.metadata` to `ScanResult.to_dict()` | 15 min |
| 2 | S4 | Log exception in `ScannerStage._ensure_plugins_loaded()` before falling through | 15 min |
| 3 | S5 | Add `from typing import Any` (or `TYPE_CHECKING` imports) to `scan_service.py` | 30 min |
| 4 | B3 | Gate `--explain` / `--ai-arch` from mutating finalized `ScanResult` | 2–3 h |
| 5 | S2 | Add `schema_version: "scan_result.v1"` to JSON; `codecto:schemaVersion` to SARIF | 1–2 h |
| 6 | S3 | Extend `DBScan` schema + wire population in dashboard sync | 2–3 h |

**Total estimated effort: 6–9 hours.**

After steps 1–5, V1 is releasable. Step 6 (dashboard) can follow immediately after tagging if dashboard is not GA.

---

*End of verification.*
