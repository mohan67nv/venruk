# GA-3B — Enterprise Scale Architecture Review
## Venruk/CodeCTO · Principal Architect + Enterprise Platform Architect

**Date:** 2026-06-24
**Assumptions validated:** 20M LOC · 500 repos · 2,000 engineers · 100K findings · 10-year retention · 500 scans/hour

---

## Executive Summary

Venruk/CodeCTO is a well-hardened **single-repository, single-process analysis pipeline**. GA-3A guardrails, atomic I/O, schema versioning, and observability persistence are all production-quality for their design envelope. Against Fortune 500 assumptions, the architecture is **not deployable without fundamental redesign**. The dominant failure modes are: (1) full in-RAM NetworkX graphs with per-entrypoint BFS path-list copy amplification driving **14–32 GB** per scan; (2) no job queue or horizontal scale; (3) a dashboard schema that retains only one snapshot and deletes all findings on every sync; (4) monolithic JSON materialization for reports, SARIF, and cache. A critical architectural note: GA-3A hard-caps attack paths at **10,000 total / 20 per finding**, which prevents the 4 GB worst-case path explosion — but the truncation itself can produce silent false UNREACHABLE verdicts, as documented in the GA-3A Observability Persistence work.

---

## Bottleneck Matrix

| # | Bottleneck | Evidence | Failure Mode | Scale Threshold | Severity | Classification |
|---|---|---|---|---|---|---|
| 1 | BFS path copy-on-write amplification | `reachability_analyzer.py:694–696` | Multi-GB `_PathInfo` dicts; BFS hours-long | 200 EP × 50K nodes × depth 15 | **Critical** | V2 |
| 2 | Per-EP reachability cache duplication | `reachability_analyzer.py:202, 587–622` | 10–30 GB `_reachability_cache` per scan | 200 EP × 50K nodes/EP | **Critical** | V2 |
| 3 | GA-3A silent truncation → false UNREACHABLE | `reachability_analyzer.py:248–249, 852–854` | Compliance false negatives | `max_total_attack_paths=10K` at scale | **Critical** | RC1 (policy gate) / V1.1 (configurable caps) |
| 4 | Full NetworkX graph in RAM | `graph.py:91, 134–136` | OOM; no spill-to-disk | ~1M nodes / 10M edges | **Critical** | V2 |
| 5 | `CallSiteReport` in memory | `ast_builder.py:50–51`, `risk.py:107–118` | OOM alongside graph | ~10M call sites × ~300 B ≈ 3 GB | **Critical** | V2 |
| 6 | `ScanResult` monolith + metadata block | `models.py:360–371`, `scan_service.py:619–625` | 300 MB–1 GB peak at serialization | 100K findings + 10K attack paths | **High** | V1.1 |
| 7 | SARIF full materialization, no streaming | `sarif.py:86–99, 139` | OOM; GitHub 10 MB upload rejection | ~8K–12K findings (no codeFlows) | **High** | V1.1 |
| 8 | `cache.json` monolithic full rewrite | `cache.py:33–34, 63–80` | 500 MB–2 GB file; last-writer-wins stale incremental results | 50K–100K file entries | **High** | V2 |
| 9 | Dashboard: no history, hard-delete sync | `server.py:46–80`, `db.py:74–90` | Data loss; no 10-year audit trail | Any multi-scan retention requirement | **Critical** | V2 |
| 10 | SQLite single-writer + full-table load | `db.py:145–165`, `server.py:90` | Lock contention; API timeout | >1M `findings` rows or >10 concurrent writers | **High** | V1.1 (Postgres path exists) |
| 11 | `run_merge_graphs` in-memory NetworkX compose | `graph.py:59–74` | OOM merging 500 repo graphs | 500 graphs × ~500 MB–2 GB each | **Critical** | V3 |
| 12 | Cross-repo reachability impossible | `scan_service.py:422`, `graph.py:47–76` | Org blast-radius queries infeasible | 2+ repos with shared libs | **Critical** | V3 |
| 13 | Synchronous pipeline, no orchestration | `pipeline.py:70–75`, `scan_service.py:476–484` | Runner OOM stampede at CI burst | 50+ concurrent scans × 8+ GB/scan | **Critical** | V3 |
| 14 | Full AST reparse per scan | `graph.py:149–151`, `ast_builder.py:90–114` | CI queue hours-long on monorepo | 20M LOC / 100K+ files | **High** | V2 |
| 15 | `nx.all_simple_paths` legacy exponential | `graph.py:167–168` | Infinite hang if invoked | Any multi-path query | **Medium** | V1.1 |
| 16 | `Finding.to_dict()` drops `metadata` | `models.py:233–257` vs `risk.py:136–139` | 10-year JSON replay loses per-finding reachability | Any archived JSON report | **High** | V1.1 |
| 17 | Dashboard severity enum mismatch | `server.py:114` vs `models.py:28` | Critical count always 0 | Any scan | **Medium** | RC1 |
| 18 | Entrypoint truncation silent (now fixed) | `reachability_analyzer.py:179–180` | 600/800 entrypoints silently dropped; now persisted via `analysis_complete` | entrypoints > 200 | **High** | V1.1 (configurable) |

---

## Detailed Analysis

### 1. BFS Path Copy-on-Write Amplification

**Code evidence:**
```python
# reachability_analyzer.py:694–696
if target not in visited:
    visited.add(target)
    stack.append((target, path + [target], hops + 1, is_uncertain))
```

Every BFS edge expansion allocates a **new list** `path + [target]`. At graph depth 15 with branching factor 4, one entrypoint's BFS traverses up to 4¹⁵ candidate paths before deduplication. Even with visited-set pruning, intermediate path objects accumulate before GC.

**Memory amplification:** If 50,000 nodes are reached from one entrypoint with avg path length 15, total list allocation ≈ **50K × 15 strings × ~50 B per string ID = ~37 MB per entrypoint**. At 200 entrypoints with minimal cache reuse, **~7 GB** from path lists alone.

**Scale threshold:** OOM emerges at **~50+ entrypoints × 50K+ reachable nodes × depth >10**.

**Recommended V2 architecture:** Replace with **predecessor-map BFS** — store only `{node: parent_node}` per entrypoint; reconstruct paths lazily on demand. Memory drops from O(V × L) to O(V) per entrypoint. 10–30× reduction.

---

### 2. Per-Entrypoint Reachability Cache Duplication

**Code evidence:**
```python
# reachability_analyzer.py:202
self._reachability_cache: dict[str, dict[str, _PathInfo]] | None = None
# Populated at 587–622: one inner dict per entrypoint, keyed by reached node.
```

`_PathInfo` stores a full `path: list[str]`. If 200 entrypoints each reach 50,000 nodes, the cache is **10M `_PathInfo` entries** — not shared between entrypoints even when subgraphs overlap.

**Worst-case RAM:** 10M entries × ~1.5 KB per `_PathInfo` = **~15 GB**.

The cache is **not shared between scans**, **not persisted**, and destroyed when scan completes.

**Recommended V2 architecture:** Shared multi-source predecessor BFS; single `{(ep_id, target_node): shortest_path_cost}` table; evict on memory pressure; persist to disk keyed by `(repo, commit_sha, graph_hash)`.

---

### 3. GA-3A Silent Truncation → False UNREACHABLE

**Status:** `analysis_complete` and `limits_hit` are now persisted in `attack_paths.v1` (GA-3A Observability Persistence, this sprint).

**Remaining gap:** The caps themselves (`max_total_attack_paths=10K`, `max_paths_per_finding=20`, `max_entrypoints_bfs=200`) are **hardcoded** in `reachability_analyzer.py` and not configurable via `venruk.toml`. A 1,000-entrypoint service silently drops 800 EPs and gets `analysis_complete: false` with no way for the user to raise the cap short of modifying source code.

**Code evidence:** `reachability_analyzer.py:172–180` (constructor defaults).

**Recommended V1.1:** Expose all three `max_*` params in `venruk.toml` under `[reachability]`.

---

### 4. Full NetworkX Graph in RAM

**Code evidence:**
```python
# graph.py:91
self.graph = nx.DiGraph()
```

No disk-backed storage. `export_json()` (`graph.py:134`) calls `nx.node_link_data(self.graph)` — doubles RAM transiently.

**NetworkX RAM model:**
- ~300–500 B per node (with attribute dict)
- ~200–300 B per edge (with label dict)
- 1M nodes / 10M edges ≈ **2.5–6 GB** graph alone

**20M LOC estimate:** ~1.2M callable nodes, ~8M call edges → **3–6 GB graph**, before `CallSiteReport` (~3 GB) or `ReachabilityReport`.

**Scale threshold:** 16 GB CI runner OOM at **~600K–1M nodes**.

**Recommended V2:** On-disk graph DB (Kùzu embedded columnar or RocksDB-backed adjacency lists); read-only BFS over memory-mapped structures; periodic snapshot to object store.

---

### 5. `CallSiteReport` In-Memory

**Code evidence:** `ast_builder.py:50–51` accumulates all call sites into a list. `risk.py:107–118` passes the full report to `ReachabilityAnalyzer`.

**RAM at 20M LOC:** ~10M call sites × ~300 B = **~3 GB**. Combined with the graph, peak RAM exceeds **6–9 GB** before BFS cache begins.

**Recommended V2:** Stream call-site indexing to a SQLite shard or memory-mapped array; pass a cursor/query interface to the analyzer.

---

### 6. `ScanResult` Monolith

**Code evidence:** `scan_service.py:619–625` assigns the full `attack_path_block` dict into `ScanResult.metadata`. `json_report.py:26–27` calls `result.to_dict()` + `json.dumps()`.

**RAM model at 100K findings (GA-3A capped):**

| Component | RAM |
|---|---|
| `Finding` × 100K | 200–400 MB |
| `finding_meta` + `finding_diagnostics` × 100K | ~45 MB |
| `attack_paths` × 10K (capped) | ~20 MB |
| `ScanResult.to_dict()` peak (2× transient) | +300–500 MB |
| `json.dumps(indent=2)` peak | +300–500 MB |
| **Peak at serialization** | **~900 MB – 1.5 GB** |

**Uncapped hypothetical (2M paths):** `json.dumps` peak = **4–8 GB** → `MemoryError` on standard CI.

**Recommended V1.1:** Streaming report writers (NDJSON iterators per finding); don't materialize full `to_dict()` in one call.

---

### 7. SARIF Generation

**Code evidence:** `sarif.py:139` — `sarif_str = json.dumps(sarif_doc, indent=2, default=str)` — full in-memory materialization.

**GitHub Advanced Security 10 MB limit:**

| Findings | SARIF size (no codeFlows) | With 3 codeFlows × 20 nodes |
|---|---|---|
| 1,000 | ~1 MB | ~3–5 MB |
| 8,000 | ~8–10 MB | **over 10 MB** |
| 100,000 | **~120–200 MB** | **infeasible** |

**Recommended V1.1:** Shard SARIF by rule/severity; emit one `.sarif` file per category + `sarif-manifest.json` for upload orchestration.
**V2:** Streaming NDJSON SARIF writer.

---

### 8. Monolithic `cache.json`

**Code evidence:**
```python
# cache.py:63–80
new_files_cache = {}
for fp in source_files:
    full_path = self.root_path / fp
    if full_path.exists():
        file_hash = self._compute_hash(full_path)
        new_files_cache[fp] = {"hash": file_hash, "findings": findings_by_file[fp]}
self._cache_data["files"] = new_files_cache
# ... atomic write (V1-1 — now crash-safe)
```

Every save re-hashes **all** source files, rebuilds the entire dict, serializes with `indent=2`. At 100K files with 2 findings each, cache file ≈ **500 MB – 2 GB**.

**Load:** reads entire file into memory on `__init__`. At 1 GB cache file, every scanner startup loads 1 GB before doing anything.

**Concurrent CI:** Atomic replace prevents corruption (V1-1) but two jobs completing near-simultaneously → second job's replace overwrites first job's incremental data. Cache drift, not file corruption.

**Recommended V2:** Per-file cache shards at `.venruk/cache/<2-char-prefix>/<file-hash>.json`; SQLite KV store with WAL; or content-addressable `.venruk/cas/` directory.

---

### 9. Dashboard: No History, Hard-Delete Sync

**Code evidence:**
```python
# server.py:46–80
db.query(DBFinding).delete()          # deletes ALL findings
db.add(DBScan(id="latest", ...))
for finding in loaded_findings:
    db.add(DBFinding(id=finding["id"], scan_id="latest", ...))
```

Every sync wipes the entire `findings` table and reloads from `cache.json`. There is no `(repo_id, commit_sha, scan_id)` composite key. `DBFinding.id` is the finding ID alone — cross-scan history is structurally impossible.

**10-year retention row estimate:** 500 repos × 365 days × 10 years = 1,825,000 scans × 100K findings = **182.5 billion rows** — infeasible on this schema.

**Recommended V2:** Immutable scan records (`scans` as append-only); `findings` keyed on `(scan_id, finding_id)`; sync becomes an upsert, not a wipe; separate cold-tier archival after 90 days.

---

### 10. SQLite Concurrency

**Code evidence:** `db.py:145–165` — single-connection SQLite; `server.py:90` — `db.query(DBFinding).all()` loads entire table.

**Breaking points:**

| Constraint | Threshold |
|---|---|
| Single WAL writer | Concurrent `/api/sync` → `database is locked` |
| Full-table SELECT | >100K rows → seconds latency; >1M rows → OOM |
| No `severity` index | Analytics queries full-scan |
| `DBFinding` PK without `scan_id` | Re-sync overwrites cross-scan identity |

**Path to PostgreSQL exists:** `db.py:113–124` wires `DATABASE_URL`/`SUPABASE_DB_URL`. `alembic upgrade head` handles schema. **V1.1 action:** Make Postgres the documented production target; SQLite = dev-only.

---

### 11–13. Multi-repo Graph, Cross-repo Reachability, Distributed Execution

These three bottlenecks are structurally linked and require V3 platform investment:

- **`run_merge_graphs`** loads all repo graphs into a single NetworkX DiGraph in RAM: 500 × 500 MB = 250 GB infeasible.
- **Cross-repo reachability** is architecturally impossible: `ScanService` takes a single `root_path`; node IDs have no repo namespace; no shared entrypoint resolution.
- **Concurrent scans** have no job queue, backpressure, or worker isolation: 50 concurrent scans × 14+ GB = **700 GB+ RAM demand**.

These require: org-level graph service with `repo_id`-namespaced nodes, federated BFS, and K8s job worker pool.

---

### 14. Full AST Reparse Per Scan

**Code evidence:** `graph.py:149–151` — `GraphStage` iterates `original_source_files` (full list). `ast_builder.py:90–114` — reads and `ast.parse`s every file.

**CI cost:** At 2,000 `.py` files/sec, 100K files → **50 seconds** AST-only. At 1M files → **~8 minutes**. Plus graph build + 200 BFS runs → **30–90+ minutes per full scan**.

For PR scans touching 5 files, this is 99.9% wasted work.

**Recommended V2:** `git diff` scoped incremental AST; persistent symbol index; boundary call-graph merge on changed modules only.

---

## Future-State Architecture

### V2 — Single-tenant Enterprise On-Prem (12–18 months)

```
┌─────────────────────────────────────────────────────────────────────┐
│  CI/CD Agent (per PR)                                               │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │  Incremental AST delta (git diff scoped, changed files only)   │ │
│  │  Graph merge service (persistent symbol index, per-repo)       │ │
│  │  Predecessor-BFS reachability (memory-mapped, disk-backed)     │ │
│  └────────────────────────────────────────────────────────────────┘ │
│           │ ScanResult (findings + metadata only, no full graph)     │
│           ▼                                                          │
│  ┌──────────────────────┐   ┌──────────────────────────────────────┐│
│  │  PostgreSQL           │   │  Object Store (S3/MinIO)             ││
│  │  - scans (append-only)│   │  - graph_snapshots/{repo}/{commit}   ││
│  │  - findings           │   │  - scan_results/{scan_id}.ndjson     ││
│  │    (partitioned by    │   │  - sarif_shards/{scan_id}/           ││
│  │     repo+month)       │   │  - cache/{file-hash}/{chunk}.json    ││
│  │  - attack_paths       │   │                                      ││
│  │  - scores             │   │                                      ││
│  └──────────────────────┘   └──────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
```

**Key changes from current:**

| Layer | Current | V2 |
|---|---|---|
| Graph storage | In-RAM NetworkX | On-disk Kùzu / RocksDB adjacency |
| BFS algorithm | Path-copy, per-EP cache | Predecessor-map, shared multi-source |
| Cache | Monolithic `cache.json` | Per-file shards / CAS directory |
| Report writers | Full in-memory `to_dict()` + `json.dumps()` | NDJSON streaming iterators |
| SARIF | Single file, in-memory | Sharded by rule/severity + manifest |
| Database | SQLite + optional Postgres | PostgreSQL only, partitioned |
| Sync model | Hard-delete + re-insert | Append-only scans, upsert findings |
| Scan history | Single snapshot (`scan_id="latest"`) | Full per-commit history |

---

### V3 — Multi-tenant SaaS (18–36 months)

```
┌──────────────────────────────────────────────────────────────────────┐
│  API Gateway (OAuth 2.0, mTLS, rate limiting)                        │
│  ┌──────────────────┐  ┌──────────────────────┐  ┌────────────────┐ │
│  │  Scan Worker     │  │  Graph Service        │  │  Reachability  │ │
│  │  Pool (K8s Jobs, │  │  (federated org,      │  │  Query Service │ │
│  │  queue, backpres)│  │  repo_id namespacing) │  │  (async jobs)  │ │
│  └──────────────────┘  └──────────────────────┘  └────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │  Multi-tenant PostgreSQL (row-level security by tenant_id)     │  │
│  │  Partitioned: findings (by tenant+month), scans, attack_paths  │  │
│  │  Materialized views for metrics dashboards                     │  │
│  └────────────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │  Object Store (per-tenant prefix isolation)                    │  │
│  │  WORM bucket (legal hold, 10-year retention)                   │  │
│  │  Immutable audit log (append-only event stream)                │  │
│  └────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Recommended Roadmap

### RC1 — Compliance safety gates (immediate)

| Item | Change | Impact |
|---|---|---|
| Fail-closed CI policy on `analysis_complete` | Document: reject UNREACHABLE gates when `metadata.attack_paths.analysis_complete == false` | Prevents false-negative compliance claims |
| Fix dashboard severity enum | `"critical"` (lowercase) match in `server.py:114` | Critical count no longer 0 |
| Document hardcoded GA-3A caps | Publish `10K/20/200` limits in README + docs | Sets enterprise expectations |

### V1.1 — Enterprise usability (1–3 months)

| Item | Change | Impact |
|---|---|---|
| Configurable `max_*` via `venruk.toml` | `[reachability]` section, wire to `RiskStage` | Tunable per repo size; removes silent truncation |
| `Finding.to_dict()` includes reachability status | Add `reachability_status` + `reachability_confidence` | GRC tool integration; 10-year JSON replay |
| SARIF sharding | Multiple `.sarif` files + `sarif-manifest.json` | GitHub GHAS + Azure DevOps at scale |
| Postgres as default dashboard DB | Enforce Alembic; document SQLite = dev-only | Stability under concurrent load |
| Remove/guard `nx.all_simple_paths` | Remove `find_attack_paths()` or require explicit `--experimental` flag | Prevent exponential hang |
| Attack-path CLI from persisted block | Read `attack_paths.v1`, skip re-scan | UX + reduced CI cost |

### V2 — Single-tenant enterprise scale (6–18 months)

| Item | Change | Impact |
|---|---|---|
| Predecessor-map BFS | Replace `path + [target]` copy | RAM 10–30× reduction; enables 20M LOC |
| On-disk graph store | Replace in-RAM NetworkX | Enables 20M LOC scan without OOM |
| Per-file cache shards | Replace monolithic `cache.json` | Concurrent CI correctness; no last-writer-wins |
| Incremental AST | `git diff` scoped graph build | CI cost −90%+; enables PR-speed scanning |
| Normalized scan history | Append-only `scans` + partitioned `findings` | 10-year retention; compliance audit |
| Streaming JSON/SARIF export | Iterator-based writers | 100K finding reports without OOM |

### V3 — Fortune 500 multi-tenant SaaS (18–36 months)

| Item | Change | Impact |
|---|---|---|
| Distributed scan worker pool | K8s Jobs + queue + backpressure | 500 repos × 500 scans/hour |
| Multi-tenant isolation | `tenant_id` on all tables, RLS, isolated object store | Fortune 500 SaaS compliance |
| Federated org graph | Namespaced node IDs + cross-repo BFS | Org-wide blast-radius queries |
| WORM audit log + legal hold | Immutable object store + TTL policy | 10-year legal retention (MaRisk, SOC 2) |
| Reachability as a service | Async query API, decoupled from CI binary | Platform model; enables IDE + dashboard integration |

---

## Per-Scan RAM Budget Summary (20M LOC)

| Component | Estimate |
|---|---|
| NetworkX graph (~1.2M nodes, 8M edges) | 3–6 GB |
| CallSiteReport (~10M call sites) | 2–4 GB |
| Reachability cache (200 EP × ~100K nodes) | 8–20 GB |
| Findings (100K) + ScanResult metadata | 0.5–1 GB |
| **Peak per full scan** | **14–32 GB** |

Standard CI runner (16 GB): **OOM at 20M LOC without V2 redesign.**
50 concurrent scans × 14 GB minimum = **700 GB aggregate RAM** — requires distributed worker pool (V3).
