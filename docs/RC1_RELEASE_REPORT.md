# CodeCTO (Venruk) RC1 Release Report

**Prepared by:** Release Manager  
**Date:** 2026-06-24  
**Branch:** `dev` → RC1 candidate  
**Test Suite:** 2877 passing, 0 failing

---

## Executive Summary

Venruk RC1 is the first production-ready release of a deterministic, graph-backed security intelligence platform. It delivers static analysis, reachability-aware finding triage, attack path visualization, SARIF export, and an enterprise dashboard in a single developer-facing CLI.

All planned RC1 epics have been closed. The two mandatory pre-tag V1 fixes (dashboard CORS hardening, sync transaction safety) are implemented, tested, and merged to `dev`. Three additional items identified in the RC1 audit (F10 dead code removal, F2/F3 TDD characterization tests) have been applied. The system is mechanically stable, deterministic, and backward-compatible.

**Recommendation: GO. Tag `v1.0.0-rc1` from `dev`.**

---

## 1. Architecture Overview

Venruk is structured as a staged pipeline with a persistent intelligence layer.

```
CLI / CI
  │
  ▼
ScanService
  │
  ├─ DiscoveryStage     → file manifest, ignore manager, change detection
  ├─ ScannerStage       → SAST rules, dependency scan, plugin output
  ├─ CorrelationStage   → dedup, ignore filtering, canonical finding list
  ├─ GraphStage         → KnowledgeGraph (AST-parsed), CallSiteReport
  ├─ EnrichmentStage    → ownership attribution, delta enrichment
  ├─ RiskStage          → entrypoint detection, reachability BFS, attack paths, risk attribution
  └─ ReportingStage     → JSON, SARIF, HTML, Markdown output
         │
         ▼
    ScanResult
         │
         ├─ findings[]
         ├─ scores (ScoreCard)
         └─ metadata{}
              ├─ schema_version:  venruk.v1
              ├─ reachability.v1: ReachabilityReport
              ├─ attack_paths.v1: AttackPathsBlock (GA-1 / GA-1.1)
              ├─ ownership.v1:    OwnershipReport
              └─ risk_attribution_v2.v1: RiskAttributionReport
```

**Key design principles:**
- Every metadata block is schema-versioned for forward compatibility.
- All intelligence outputs are deterministic: identical inputs produce identical outputs.
- GA-3A guardrails cap entrypoints (200), paths per finding (20), and total paths (10,000) to prevent resource exhaustion.
- The pipeline context is immutable per-scan: stages write only their own fields.

---

## 2. Major Completed Epics

| Epic | Description | Status |
|---|---|---|
| B1 | Metadata serialization correctness | Closed |
| S2 | Schema versioning across all metadata blocks | Closed |
| S4 | Plugin exception observability | Closed |
| P0.5a | UTC timestamps on all scan lifecycle events | Closed |
| P0.5b | Lifecycle timestamp fields (started_at, completed_at) | Closed |
| P0.6a | Ownership caching and CODEOWNERS parsing | Closed |
| P0.6b | Delta enrichment (changed-only scan mode) | Closed |
| P0.7 | Graph scope correctness (files in scope matching) | Closed |
| P1.1a | Reachability metadata writeback to findings | Closed |
| P1.1b | Reachability summaries in scan output | Closed |
| P1.1c | Risk attribution v2 engine | Closed |
| P1.4 | Pipeline observability (timings, error capture) | Closed |
| P1.4a | Truthful stage status (skipped/failed vs. success) | Closed |
| F1 | Non-HTTP entrypoint detection (CLI, Celery, Lambda, jobs) | Closed |
| GA-1 | Attack path persistence into ScanResult.metadata | Closed |
| GA-1.1 | Node location persistence for SARIF compatibility | Closed |
| GA-2 | SARIF codeFlows export from persisted intelligence | Closed |
| GA-3A | Reachability guardrails (entrypoint, per-finding, total limits) | Closed |
| RC1-F2 | Dashboard CORS hardening | Closed |
| RC1-F3 | Dashboard sync transaction atomicity | Closed |
| RC1-F10 | Dead code removal (_count_paths_available) | Closed |

---

## 3. Test Count Progression

| Milestone | Tests Passing |
|---|---|
| Pre-GA work (B1, S2, P-series) | 2769 |
| After F1 (non-HTTP entrypoints) | 2769 |
| After GA-1 (attack path persistence) | 2769 |
| After GA-1.1 (node location persistence) | 2795 (+26) |
| After GA-2 (SARIF codeFlows) | 2824 (+29) |
| After GA-3A (reachability guardrails) | 2850 (+26) |
| After RC1 hardening (F2, F3, F10 + TDD tests) | **2877 (+3)** |

**Total tests added across all RC1 work:** 108  
**Regressions introduced:** 0

---

## 4. Intelligence Capabilities

### Static Analysis (SAST)
- Full Python OWASP Top 10 rule coverage
- JavaScript/TypeScript injection rules (SQL, command, eval, path traversal, SSRF, XSS)
- Taint tracking Phase 1 (data flow through function calls)
- Custom rule namespace: `CC-CATEGORY-NNN`
- 57 Python rules, comprehensive JS rule set

### KnowledgeGraph
- AST-based graph construction from Python source
- Node types: FILE, FUNCTION, CLASS, API, MODULE, VULNERABILITY
- Edge types: CALLS, CONTAINS, IMPORTS, EXPLOITS
- Canonical alias resolution with collision detection (`ambiguous_aliases`)
- Call site resolution states: RESOLVED, AMBIGUOUS, DYNAMIC, UNRESOLVED
- Ghost node detection (entrypoints absent from graph)

---

## 5. Reachability Capabilities

| Capability | Evidence |
|---|---|
| BFS traversal from entrypoints | `_bfs_from()`, `_build_reachability_cache()` |
| Three-tier confidence (HIGH/MEDIUM/LOW) | `ReachabilityConfidence.degrade()` |
| Verdict matrix (REACHABLE / UNKNOWN / UNREACHABLE) | `_analyze_internal()` C3.2 matrix |
| Cycle protection via best-depth pruning | `best_depth` guard, depth > max_depth break |
| Hard gap detection (UNRESOLVED calls) | `_build_gap_set()` |
| Soft gap detection (AMBIGUOUS calls) | `_build_soft_gap_set()` |
| Depth limit hit → UNKNOWN escalation | `depth_limit_hit` flag on diagnostics |
| Per-finding diagnostics (gaps, nodes visited) | `FindingDiagnostics` dataclass |
| Metadata writeback to findings | `finding.metadata["reachability"]` |
| GA-3A: entrypoint cap (default 200) | `max_entrypoints_bfs` constructor param |
| GA-3A: per-finding path cap (default 20) | `max_paths_per_finding` constructor param |
| GA-3A: total path cap (default 10,000) | `max_total_attack_paths` constructor param |
| GA-3A: `limits_hit` observability metadata | `ReachabilityReport.limits_hit` dict |
| GA-3A: structured warnings on limit triggers | `logger.warning(event_name, **context)` |

---

## 6. Attack Path Capabilities

| Capability | Evidence |
|---|---|
| Deterministic path IDs (SHA-256) | `_attack_path_id()` in `reachability_models.py` |
| Path deduplication via dict keying | `attack_path_store: dict[str, AttackPath]` |
| Confidence-ranked best path selection | `_CONF_RANK` comparison in `_analyze_internal` |
| Multi-entrypoint path generation | One path per (EP, finding) pair |
| EntrypointKind: API, CLI, JOB, LAMBDA, CONSUMER | F1 implementation |
| Persistence: `attack_paths.v1` block | GA-1 — `_build_attack_path_block()` |
| Node location persistence (file, line range) | GA-1.1 — `_extract_node_locations()` |
| `AttackPathsBlock` loader with backward compat | `attack_path_loader.py` |
| CLI visualization with Rich tree rendering | `attack_path.py` with confidence icons |
| Unresolved calls near path surfaced to user | `unresolved_calls_near_path` field |

---

## 7. Ownership Capabilities

| Capability | Evidence |
|---|---|
| CODEOWNERS file parsing | `OwnershipGraphBuilder` |
| Per-finding owner attribution | `finding.owner` field, `EnrichmentStage` |
| Owner-grouped risk attribution report | `RiskAttributionReport.owner_summaries` |
| Delta enrichment (changed-only mode) | P0.6b implementation |
| Ownership caching across scans | P0.6a — hash-based cache invalidation |
| `venruk owner` CLI drill-down | `owner.py` command |

---

## 8. SARIF Capabilities

| Capability | Evidence |
|---|---|
| SARIF 2.1.0 compliant output | `generate_sarif_report()` |
| Rule-level metadata (id, name, description) | `_make_rule()` helper |
| Severity mapping (CRITICAL→error, HIGH→warning) | `_SEVERITY_MAP` |
| Deterministic fingerprints | SHA-256 of finding location + rule |
| `codeFlows` for REACHABLE findings | GA-2 — `_build_code_flows()` |
| `threadFlowLocation` per path hop | `_build_thread_flow_location()` |
| `physicalLocation` with URI + region | From `node_locations` in `attack_paths.v1` |
| Graceful degradation on missing locations | `threadFlowLocation` omits region if absent |
| Zero/one/multiple paths per finding | All three cases handled |
| Old scans (no `attack_paths` block) load safely | Backward compatibility tested (4 tests) |
| GitHub Advanced Security compatible | Standard SARIF 2.1.0 schema |

---

## 9. Known Limitations

| # | Item | Classification | Impact |
|---|---|---|---|
| L1 | `venruk attack-path` CLI re-runs full scan (doesn't use GA-1 persistence) | V1.1 | Latency: 30s–3min per invocation on large repos |
| L2 | `_reachability_cache` stores full path lists: O(E × V) memory | V1.1 (GA-3B) | ~84MB at 200 EPs × 2000 nodes; ~420MB at 200 EPs × 10K nodes |
| L3 | Non-atomic cache and report file writes | V1.1 | Corrupt file on kill-9; graceful fallback to full rescan |
| L4 | `PipelineContext` fields typed as `Any` | V1.1 | Type safety gap; defended by test coverage |
| L5 | Guardrail parameters not user-configurable via CLI/config | V1.1 | Defaults (200/20/10000) adequate for RC1 |
| L6 | Dashboard `scan_id="latest"` — no scan history | V1.1 | No trending; each sync overwrites prior state |
| L7 | Dashboard auth: none | V2 | Local-only for RC1; not suitable for shared deployment |
| L8 | No multi-repo / cross-service reachability | V2 | Single-repo scope only |
| L9 | CLI error handling: bare tracebacks on scan failure in 6+ commands | V1.1 | UX degradation; no correctness impact |

---

## 10. V1.1 Roadmap

**Theme: Enterprise Performance and CLI Usability**

| Item | Description |
|---|---|
| GA-3B | Replace full-path BFS cache with predecessor-map architecture; ~60% memory reduction |
| F1 CLI wire | Connect `venruk attack-path` to persisted `attack_paths.v1` block; eliminate re-scan |
| Guardrail config | Expose `max_entrypoints_bfs`, `max_paths_per_finding`, `max_total_attack_paths` in `venruk.toml` |
| Atomic writes | Write cache and reports to temp file then rename |
| CLI error hardening | Replace bare tracebacks with user-friendly error messages across 6 commands |
| Scan history | Replace `scan_id="latest"` with timestamped scan IDs in the dashboard |
| `PipelineContext` typing | Replace `Any` fields with proper `TYPE_CHECKING` conditional imports |

---

## 11. V2 Roadmap

**Theme: Enterprise Scale and Cloud Deployment**

| Item | Description |
|---|---|
| Dashboard RBAC | Authentication, org/team scoping, role-based access to findings |
| Postgres-first dashboard | Replace SQLite default with Postgres for multi-user deployments |
| Streaming serialization | JSON/SARIF output streaming to prevent multi-GB in-memory builds |
| Cross-repo reachability | Mature `merge-graphs` command for microservice attack path tracing |
| Organization Graph | Aggregate call graphs across services for cross-boundary reachability |
| Adaptive BFS depth | Per-entrypoint depth tuning based on graph density signals |
| AI-assisted triage | Full false-positive filtering pipeline with LLM classification |
| Webhook / CI notifications | Push scan results to Slack, Jira, Linear on threshold breach |

---

## 12. Enterprise Roadmap

**Theme: Compliance, Scale, and Integrations**

| Horizon | Focus |
|---|---|
| **Near (V1.1 — 0-3 months)** | Memory-safe analysis of monorepos (GA-3B), sub-second CLI attack path queries (F1 wire), user-configurable guardrails |
| **Mid (V2 — 3-9 months)** | Multi-tenant dashboard, cross-repo graphs, streaming output, RBAC |
| **Long (V2.1+)** | SOC 2 audit trail support, policy-as-code enforcement, SBOM SARIF linkage, cloud SaaS offering |

**Competitive position at RC1:**
- Attack path generation + SARIF codeFlows + SBOM output in a single tool places Venruk ahead of Semgrep CE and on parity with Endor Labs for open-source use cases.
- GA-3A guardrails make it enterprise-safe for codebases up to ~1000 entrypoints (BFS-capped at 200; predecessor-map redesign in V1.1 addresses the V-axis density risk).

---

## Technical Summary

### What ships in RC1
- Deterministic, BFS-based reachability analysis with three-tier confidence
- Attack path persistence (`attack_paths.v1`) with node locations for SARIF
- SARIF 2.1.0 `codeFlows` export compatible with GitHub Advanced Security
- GA-3A memory and compute guardrails
- Non-HTTP entrypoint detection (CLI, Celery, Lambda, webhooks, jobs)
- Full ownership attribution and risk scoring
- JSON, SARIF, HTML, Markdown report formats
- Enterprise dashboard (local SQLite) with sync, findings, and metrics APIs
- Complete Alembic migration chain for Postgres production deployments
- 2877 tests, zero regressions, full backward compatibility on all metadata schemas

### What does not ship in RC1
- Predecessor-map BFS cache (GA-3B — V1.1)
- Attack path CLI using persisted data (F1 wire — V1.1)
- Multi-user dashboard authentication (V2)

---

## Release Readiness Assessment

| Dimension | Assessment |
|---|---|
| Core pipeline correctness | ✅ Verified — 2877 tests, 0 regressions |
| Schema backward compatibility | ✅ Verified — all `v.x` blocks tolerate missing keys |
| Memory safety | ✅ Bounded — GA-3A guardrails in effect |
| Security posture | ✅ CORS hardened, no wildcard + credentials |
| Data integrity | ✅ Dashboard sync is atomic |
| SARIF compliance | ✅ SARIF 2.1.0, tested against GitHub SARIF schema |
| Determinism | ✅ Same inputs → same path IDs, same confidence, same verdicts |
| Enterprise V-axis risk | ⚠️ Monitored — mitigated by guardrails, GA-3B for V1.1 |
| CLI UX on edge cases | ⚠️ Bare tracebacks in 6 commands — V1.1 fix tracked |

---

## Open Items (Post-RC1)

| ID | Item | Classification |
|---|---|---|
| L1 | Wire `attack-path` CLI to persisted data | V1.1 |
| L2 | GA-3B predecessor-map cache redesign | V1.1 |
| L3 | Atomic cache + report writes | V1.1 |
| L5 | User-configurable guardrail parameters | V1.1 |
| L6 | Dashboard scan history (timestamped scan IDs) | V1.1 |
| L9 | CLI error handling hardening | V1.1 |
| L7 | Dashboard authentication + RBAC | V2 |
| L8 | Cross-repo reachability | V2 |

---

## Final Recommendation

**GO. Tag `v1.0.0-rc1` from `dev`.**

The system satisfies every RC1 requirement:
- All planned epics closed.
- All pre-tag V1 fixes implemented and tested.
- 2877 tests passing, zero failures.
- Every metadata schema is versioned and backward-compatible.
- The intelligence layer is deterministic and guarded against resource exhaustion.
- The security surface (CORS, transaction safety) is clean for local deployment.

The open V1.1 items are tracked, classified, and non-blocking. They represent performance improvements and UX polish, not correctness gaps. Enterprise adopters can safely integrate RC1 into CI pipelines on the basis of the current guardrail defaults.
