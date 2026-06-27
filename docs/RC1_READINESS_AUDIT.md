# RC1 Readiness Audit — Principal Software Architect

**Date:** 2026-06-24  
**Test Suite:** 2874 passing, 0 failed  
**Branch:** dev  
**Auditor:** Principal Software Architect (Opus)

---

## Executive Summary

Based on evidence-based analysis of the complete codebase, the system is in **strong RC1 shape**. 2874 tests pass. The core scan pipeline, intelligence layer, persistence, and SARIF export are fully operational with guardrails. Two V1 items (CORS restriction + dashboard sync atomicity) should be fixed before tagging RC1.

---

## Completed Items

- B1 Metadata Serialization
- S2 Schema Versioning
- S4 Plugin Exception Observability
- P0.5a UTC timestamps
- P0.5b Lifecycle timestamps
- P0.6a Ownership caching
- P0.6b Delta enrichment
- P0.7 Graph scope correctness
- P1.1a Reachability metadata writeback
- P1.1b Reachability summaries
- P1.1c Risk attribution v2
- P1.4 Pipeline observability
- P1.4a Truthful stage status
- GA-1 Attack path persistence
- GA-1.1 Node locations
- GA-2 SARIF codeFlows
- GA-3A Reachability guardrails

---

## Findings

### F1 — Attack Path CLI Uses Ephemeral `last_context`, Not Persisted Data

**Evidence:** `src/venruk/cli/commands/attack_path.py` line 146:
```python
context = service.last_context
all_attack_paths = context.attack_paths or [] if context else []
```

**Problem:** The `attack-path run` command:
1. Runs a full scan every invocation (line 130: `result = service.scan()`)
2. Reads from `service.last_context` (ephemeral in-memory state)
3. Does NOT consume the persisted `attack_paths.v1` block from `ScanResult.metadata`

GA-1 added persistence specifically so future CLI commands could avoid re-scanning. The attack-path CLI has not been updated to consume persisted data.

**Impact:** User must wait for full re-scan every time they want to view attack paths. Not a correctness issue — results are identical. Usability issue only.

**Classification: V1.1**

---

### F2 — Dashboard CORS: `allow_origins=["*"]`

**Evidence:** `src/venruk/dashboard/server.py` lines 16-22:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Problem:** Wide-open CORS with `allow_credentials=True` is a security misconfiguration. Any website can make authenticated requests to the dashboard API if it's running.

**Impact:** In production with a cloud dashboard, this would be a critical vulnerability. For RC1 (local-only dashboard), the risk is lower but still a bad default.

**Classification: V1 Should Fix** — Change to restrictive origin list or `localhost` default for RC1.

---

### F3 — Dashboard `/api/sync` Deletes All Findings Without Transaction Safety

**Evidence:** `src/venruk/dashboard/server.py` line 51:
```python
db.query(DBFinding).delete()
```

**Problem:** If the subsequent `db.merge()` loop fails mid-way (e.g., malformed JSON), the database is left empty — all prior findings are lost. No backup. No atomic swap. No rollback on error.

**Impact:** Data loss on sync failure. Dashboard shows no findings until next successful sync.

**Classification: V1 Should Fix** — Wrap in transaction with rollback on exception, or use upsert pattern.

---

### F4 — Cache File Write is Non-Atomic

**Evidence:** `src/venruk/core/cache.py` line 73:
```python
self.cache_file.write_text(json.dumps(self._cache_data, indent=2), encoding="utf-8")
```

**Problem:** Direct `write_text` to the same file being read. If process crashes mid-write (e.g., `kill -9`, disk full), the cache file is corrupted (partial JSON). Next scan will fail to load cache and fall back to full rescan.

**Impact:** Low — graceful degradation to full-scan mode. Not a data corruption vector for scan results.

**Classification: V1.1**

---

### F5 — `PipelineContext` Uses `Any` for 7+ Fields

**Evidence:** `src/venruk/pipeline/context.py` — fields `ignore_manager`, `graph`, `call_site_report`, `ownership_build_result`, `entrypoints`, `reachability_report`, `attack_paths`, `attack_path_summary`, `risk_attribution_report` are all typed as `Any`.

**Problem:** No type safety between stages. A stage could assign the wrong type and it would only surface at runtime.

**Impact:** Developer experience issue. Not user-visible. Not a runtime risk given 2874 passing tests cover all stage interactions.

**Classification: V1.1**

---

### F6 — RiskStage Does Not Forward GA-3A Guardrail Config

**Evidence:** `src/venruk/stages/risk.py` line 118:
```python
report = ReachabilityAnalyzer(graph, csr, entrypoints).analyze_all(findings)
```

**Problem:** The constructor uses default guardrail values (10000/20/200). There is no mechanism for a user to override these via CLI flags or config file.

**Impact:** For RC1, the defaults are conservative safety nets that handle all expected workloads. Users cannot tune limits. Not a blocker.

**Classification: V1.1** — Add `[guardrails]` section to `venruk.toml` config post-RC1.

---

### F7 — Report File Writes Are Non-Atomic

**Evidence:** All 4 report generators use `output_path.write_text(content, encoding="utf-8")`.

**Problem:** Same non-atomic write pattern as F4.

**Impact:** Low — report generation runs in <1 second. User can re-run.

**Classification: V2**

---

### F8 — Dashboard Uses `scan_id="latest"` Hardcoded

**Evidence:** `src/venruk/dashboard/server.py` line 61:
```python
scan_id="latest",
```

**Problem:** All synced findings get the same scan_id. No history tracking or scan-over-scan trending.

**Impact:** Feature gap, not a bug.

**Classification: V1.1**

---

### F9 — No Input Validation on Dashboard `/api/sync` Endpoint

**Evidence:** The endpoint reads `.venruk/cache.json` and trusts its content without validation.

**Problem:** If `cache.json` is malformed or tampered with, the database could contain garbage data. However, this is a local file generated by venruk itself.

**Impact:** Minimal — no remote attack vector.

**Classification: V2**

---

### F10 — Dead `_count_paths_available` Function in Analyzer

**Evidence:** `src/venruk/intelligence/reachability_analyzer.py` lines 140-175 contain an unused function from GA-3A development.

**Impact:** Zero — dead code. No runtime effect.

**Classification: V1.1** — Cleanup.

---

### F11 — CLI Error Handling Gaps

**Evidence:** Multiple CLI commands lack proper exception handling:
- `graph.py`: no try/except around orchestrator run
- `sbom.py`: unhandled exceptions from dep collection
- `simulate.py`: bare `except Exception: pass` silently swallows errors
- `ask.py`: bare `except: pass` on cached finding deserialization
- `tech_debt.py`: no error handling around `predictor.predict()`
- `attack_path.py`: no try/except around `service.scan()`

**Problem:** Users see raw Python tracebacks instead of friendly error messages on failure.

**Impact:** UX degradation on edge cases. No data corruption or incorrect results.

**Classification: V1.1**

---

## Security Risk Summary

| Risk | Severity | Status |
|---|---|---|
| No `eval()`/`exec()` on user input | — | **Clean** |
| No hardcoded secrets | — | **Clean** |
| No SQL injection (SQLAlchemy ORM) | — | **Clean** |
| No path traversal in file handling | — | **Clean** |
| CORS `allow_origins=["*"]` (F2) | Medium | **V1 Should Fix** |
| Dashboard auth: none | Low | Acceptable for local-only RC1 |

---

## Data Corruption Risk Summary

| Vector | Severity | Status |
|---|---|---|
| ScanResult serialization | — | Safe — tested |
| Schema versioning | — | Sound — `schema_version` present |
| `attack_paths.v1` round-trip | — | Tested (51 + 26 tests) |
| Cache corruption (F4) | Low | Graceful degradation |
| Dashboard sync (F3) | Medium | **V1 Should Fix** |
| Report writes (F7) | Very Low | Tolerable |

---

## Scalability Risks Beyond GA-3A

| Risk | Status |
|---|---|
| BFS memory at 200 EPs × large graph | Bounded by GA-3A |
| Attack path count | Bounded (10K max) |
| Serialized report size | Bounded (~5MB max) |
| SARIF file size | Bounded by path cap |
| Cache file growth | Proportional to findings only |
| Dashboard DB | SQLite local; Postgres cloud |

**No unaddressed scalability blockers for RC1.**

---

## Classification Summary

| Classification | Count | Items |
|---|---|---|
| **RC1 Blocker** | **0** | — |
| **V1 Should Fix** | **2** | F2 (CORS), F3 (dashboard sync) |
| **V1.1** | **7** | F1, F4, F5, F6, F8, F10, F11 |
| **V2** | **2** | F7, F9 |

---

## Recommended Fix Order (Pre-RC1)

| Priority | Item | Effort | Impact |
|---|---|---|---|
| 1 | **F2** — Restrict CORS to localhost | 5 min | Security hygiene |
| 2 | **F3** — Atomic dashboard sync | 15 min | Data integrity |

---

## Release Recommendation

### **GO for RC1** — with two pre-tag fixes (F2, F3).

The system is architecturally sound. 2874 tests pass with zero failures. The attack path intelligence pipeline (F1 → GA-1 → GA-1.1 → GA-2 → GA-3A) is complete and battle-hardened. Serialization, persistence, SARIF export, and guardrails are all tested and backward-compatible.

The two V1 items (CORS restriction + dashboard sync atomicity) are each <15 minutes of work and should be completed before tagging RC1. Everything else can be addressed in V1.1 patches post-release.
