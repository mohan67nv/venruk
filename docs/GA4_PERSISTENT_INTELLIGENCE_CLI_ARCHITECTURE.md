# GA-4 Phase 1 — Persistent Intelligence CLI Architecture

**Principal Software Architect — Venruk**  
**Date:** 2026-06-25  
**Status:** Proposal — Pre-Implementation Review

---

## Executive Summary

Venruk today is a **stateless scan pipeline**. Every command rebuilds the graph, reruns analysis, and discards results on exit. This architecture has a hard ceiling: it cannot serve 20M LOC repositories, 2,000 engineers sharing results, or AI Copilot workflows that need sub-100ms intelligence lookups.

The GA-4 architecture transforms Venruk into a **locally-indexed intelligence store** with a **read-optimized query layer**. The mental model shifts from:

> "Run a scan and show results"

to:

> "Maintain a local intelligence index. Query it. The index is always up to date."

This is the same architectural shift Git made when it introduced the index (staging area) between working tree and history. The scan pipeline becomes a **write path**. Every CLI command becomes a **read path**.

---

## Part I — Current Architecture Diagnosis

### 1.1 The stateless pipeline today

```
venruk scan
  │
  ├─ Discovery
  ├─ Graph construction        (expensive: O(LOC))
  ├─ Call graph resolution     (expensive: O(E log V))
  ├─ ReachabilityAnalyzer      (expensive: O(V × E))
  ├─ AttackPathBuilder
  ├─ CorrelationEngine
  ├─ RiskStage
  ├─ ScanService.persist()     ← writes cache.json + ScanResult.metadata
  └─ EXIT                      ← all analysis structures freed from memory

venruk attack-path             ← NEXT DAY
  │
  ├─ Reload cache.json
  ├─ Rebuild graph              ← O(LOC) again
  ├─ Rerun ReachabilityAnalyzer ← O(V × E) again
  └─ Display results
```

Every subsequent command pays the full O(LOC) + O(V × E) cost. On a 20M LOC repository this is measured in minutes, not milliseconds.

### 1.2 What is actually persisted today

```
.venruk/
└── cache.json                  ← findings + metadata (atomic write, GA-3A)
    ├── findings[]
    │   └── each finding has metadata["reachability"] (in-memory only, NOT persisted)
    └── metadata{}
        ├── attack_paths.v1     ← GA-1/GA-1.1/GA-3A: attack paths + node locations
        ├── reachability.v2     ← P1.1: reachability summaries
        ├── risk_attribution_v2.v1
        └── ownership.v1
```

The data is there. The read layer is not.

### 1.3 Root architectural deficits

| Deficit | Impact |
|---------|--------|
| No query API over persisted data | Every command re-scans |
| `cache.json` is a single blob | Cannot query without deserializing everything |
| `attack_path_loader.py` is read-only and low-level | No query, filter, or join operations |
| No scan identity (`scan_id` is 8-char truncated hash) | Multi-scan comparison impossible |
| No staleness model | No way to know if cached results are fresh |
| `ScanResult` has no `from_dict()` | Round-trip impossible |
| `Finding.to_dict()` drops `metadata` | Reachability lost on serialize |
| Dashboard reads from `cwd` | Not portable |

---

## Part II — Target Architecture

### 2.1 Mental model: The Intelligence Store

```
┌─────────────────────────────────────────────────────────────────┐
│                     VENRUK INTELLIGENCE STORE                   │
│                                                                  │
│  .venruk/                                                        │
│  ├── index.db          ← SQLite intelligence index              │
│  ├── scans/            ← scan artifacts (immutable)             │
│  │   ├── <scan_id>/                                             │
│  │   │   ├── manifest.json   (scan metadata, timestamps)        │
│  │   │   ├── findings.msgpack                                   │
│  │   │   ├── attack_paths.msgpack                               │
│  │   │   ├── graph.json      (optional, large)                  │
│  │   │   └── sarif.json      (pre-rendered SARIF)               │
│  │   └── latest -> <scan_id> (symlink, updated atomically)      │
│  └── cache.json        ← backward-compatible (deprecated path)  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

The critical design decision: **the scan artifact store is append-only and immutable**. A scan writes once. CLI commands read from immutable artifacts. The `index.db` provides fast query over all scans.

### 2.2 The three planes

```
┌──────────────────────────────────────────────────────────────────┐
│ WRITE PLANE                                                       │
│  venruk scan → ScanPipeline → ScanWriter → .venruk/scans/<id>/  │
│  (unchanged pipeline, new persistence target)                     │
├──────────────────────────────────────────────────────────────────┤
│ INDEX PLANE                                                       │
│  IndexBuilder reads scan artifacts → writes index.db             │
│  Runs: post-scan, on demand (venruk index rebuild)               │
│  Contents: findings, attack paths, ownership, reachability       │
├──────────────────────────────────────────────────────────────────┤
│ READ PLANE                                                        │
│  Every CLI command → IntelligenceStore.query() → index.db        │
│  No graph rebuild. No analysis rerun. Pure SQL.                  │
└──────────────────────────────────────────────────────────────────┘
```

### 2.3 Intelligence Store public interface

```python
class IntelligenceStore:
    """
    Single facade for all CLI read operations.
    Backed by SQLite index.db.
    Never rebuilds the graph. Never reruns analysis.
    """
    # Finding queries
    def get_finding(self, finding_id: str) -> Finding | None
    def list_findings(self, *, scan_id=None, severity=None,
                      status=None, owner=None, file=None) -> list[Finding]
    def get_finding_reachability(self, finding_id: str) -> ReachabilityMeta | None
    def get_finding_attack_paths(self, finding_id: str,
                                 max_paths=3) -> list[AttackPath]

    # Scan queries
    def get_scan(self, scan_id: str) -> ScanManifest | None
    def list_scans(self, *, limit=10, branch=None) -> list[ScanManifest]
    def latest_scan(self) -> ScanManifest | None
    def diff_scans(self, base: str, head: str) -> ScanDiff

    # Intelligence queries
    def get_owner(self, file_path: str) -> OwnershipRecord | None
    def get_attack_surface(self) -> list[Entrypoint]
    def get_reachability_summary(self) -> ReachabilityStats
    def is_analysis_complete(self) -> bool

    # Health
    def is_stale(self) -> StaleReason | None
    def store_version(self) -> str
```

---

## Part III — Read Path for Every CLI Command

### 3.1 `venruk attack-path <finding_id>`

**Today:** Rebuild graph (O(LOC)) → Rerun ReachabilityAnalyzer (O(V×E)) → Display

**GA-4:**
```
IntelligenceStore.get_finding_attack_paths(finding_id)
  └─ SELECT attack_paths WHERE finding_id = ?
  └─ JOIN node_locations ON path_node_ids
  └─ render as ASCII tree
Latency target: < 50ms on 20M LOC
```

### 3.2 `venruk why <file>:<line>`

**Today:** re-scan to find finding at location, rebuild graph, display.

**GA-4:**
```
IntelligenceStore.list_findings(file=file, line=line)
  └─ SELECT findings WHERE file_path = ? AND start_line <= ? AND end_line >= ?
  └─ JOIN reachability_meta, attack_paths
  └─ render: finding + reachability status + shortest attack path
Latency target: < 20ms
```

### 3.3 `venruk explain <finding_id>`

**Today:** re-scan, then pass to AI.

**GA-4:**
```
finding = IntelligenceStore.get_finding(finding_id)
attack_paths = IntelligenceStore.get_finding_attack_paths(finding_id)
→ pass to AIReviewer (no scan required)
Latency: AI latency only (store lookup < 10ms)
```

### 3.4 `venruk owner <file_path>`

**GA-4:**
```
IntelligenceStore.get_owner(file_path)
  └─ SELECT ownership WHERE file_path = ?
Latency: < 5ms
```

### 3.5 `venruk diff [base] [head]` (new command)

```
IntelligenceStore.diff_scans(base_scan_id, head_scan_id)
  └─ SELECT findings in head NOT IN base   (new findings)
  └─ SELECT findings in base NOT IN head   (resolved findings)
  └─ SELECT findings in both with changed severity  (regressions)
Latency: < 200ms (index join, no analysis)
```

Examples:
```
venruk diff                           # HEAD vs previous FULL scan
venruk diff --base v2.0.0             # HEAD vs git tag
venruk diff --base main --head HEAD   # branch comparison
venruk diff 3f8a2c91 7b3e10f4        # two specific scan IDs
```

### 3.6 `venruk ci review-pr` (enhanced)

**GA-4:**
```
# If current HEAD has already been scanned (same git SHA):
if IntelligenceStore.latest_scan().git_sha == current_sha:
    result = IntelligenceStore.get_scan_result(latest_scan_id)  # < 100ms
else:
    result = pipeline.run()  # full scan only when needed
```

---

## Part IV — Cache Lifecycle and Invalidation

### 4.1 Scan identity

Current `scan_id` is an 8-char truncated hash. This is inadequate for multi-scan retention, CI/CD correlation, and dashboard timelines.

**GA-4 scan identity:**
```
scan_id = sha256(<repo_root> + <git_sha> + <scan_mode> + <venruk_version>)[:24]
```

- **Deterministic**: same inputs always produce the same ID
- **Collision-resistant**: 24 hex chars = 96 bits
- **Correlatable**: same git SHA across machines produces the same ID
- **Filterable by mode**: QUICK vs FULL vs CHANGED produce different IDs

### 4.2 Staleness model

```python
class StaleReason(Enum):
    GIT_SHA_CHANGED    = "git_sha_changed"    # working tree uncommitted changes
    UNCOMMITTED_FILES  = "uncommitted_files"  # git diff --stat non-empty
    VENRUK_UPGRADED    = "venruk_upgraded"    # venruk version changed
    SCHEMA_BUMPED      = "schema_bumped"      # intelligence schema version changed
    TTL_EXPIRED        = "ttl_expired"        # configurable (default: 7 days)
    STORE_CORRUPT      = "store_corrupt"      # index.db integrity check failed
    NO_SCAN            = "no_scan"            # no scan exists at all
```

Staleness is **advisory, never blocking**. Commands display a staleness banner but never refuse to answer.

```
⚠  Results from scan 3f8a2c91 (2 hours ago, 14 uncommitted files).
   Run `venruk scan` to refresh.
```

### 4.3 Retention policy

```toml
# .venruk/config.toml
[store]
max_scans_retained = 50          # per repository
max_store_size_mb  = 500         # triggers GC
retention_days     = 30          # TTL for scan artifacts
keep_full_scans    = 5           # always retain last N FULL scans
keep_tagged_scans  = true        # never GC scans with a git tag
```

GC algorithm: LRU eviction of QUICK/CHANGED scans. FULL scans and tagged scans are preserved.

### 4.4 Immutability guarantee

The store is **append-only**. Old scan artifacts are never modified. "Invalidation" means "this scan is stale for the current working tree" — not "delete the scan." Old scans remain queryable for `venruk diff`, history views, and audit trails.

---

## Part V — Multi-Scan Support

### 5.1 Store layout

```
.venruk/scans/
├── 3f8a2c91e7ab12cd/          ← FULL scan, git tag v2.1.0
│   ├── manifest.json
│   ├── findings.msgpack
│   └── attack_paths.msgpack
├── 7b3e10f4a29c88ef/          ← QUICK scan, git sha abc123
│   ├── manifest.json
│   └── findings.msgpack        (attack_paths absent for QUICK scans)
└── latest -> 7b3e10f4a29c88ef  ← symlink, updated atomically
```

### 5.2 Scan manifest schema

```json
{
  "schema_version": "scan_manifest.v1",
  "scan_id": "3f8a2c91e7ab12cd",
  "timestamp_utc": "2026-06-25T00:00:00Z",
  "git_sha": "abc123def456",
  "git_branch": "main",
  "git_tag": "v2.1.0",
  "git_dirty": false,
  "scan_mode": "FULL",
  "venruk_version": "1.0.0",
  "intelligence_schema": "4.0",
  "root_path": "/home/user/myrepo",
  "files_scanned": 4821,
  "lines_scanned": 1847392,
  "duration_seconds": 47.3,
  "analysis_complete": true,
  "limits_hit": {}
}
```

---

## Part VI — Incremental Scan Interaction

### 6.1 CHANGED mode delta model

CHANGED mode scans only modified files. GA-4 tracks this explicitly:

```
CHANGED scan produces a "delta artifact":
  - new findings introduced in changed files
  - resolved findings removed from changed files
  - reachability re-evaluated for changed findings only

IntelligenceStore merges delta onto the last FULL scan baseline:
  effective_findings = last_full_scan.findings
    MINUS  delta.resolved_finding_ids
    PLUS   delta.new_findings
```

This is identical to how Git merges a working-tree delta onto commit history. The base FULL scan is never modified.

### 6.2 Incremental freshness tracking

```python
class ScanFreshness:
    base_scan_id: str              # last FULL scan
    delta_scan_id: str | None      # most recent CHANGED scan applied
    uncovered_files: list[str]     # files not in any scan
    effective_coverage_pct: float  # % of LOC covered by effective result
```

CLI commands display freshness prominently when `effective_coverage_pct < 95%`.

---

## Part VII — Enterprise Scalability

### 7.1 The 20M LOC problem

A 20M LOC repository will produce:
- ~100K findings (after correlation)
- ~400K attack paths
- ~1M graph nodes
- `findings.msgpack` ~200–800MB

SQLite handles this. The key constraint: **never load everything into memory**. All queries use `LIMIT/OFFSET` or cursor-based pagination.

### 7.2 Index.db schema

```sql
CREATE TABLE scans (
    scan_id      TEXT PRIMARY KEY,
    manifest     TEXT NOT NULL,
    scan_mode    TEXT NOT NULL,
    git_sha      TEXT,
    timestamp    INTEGER NOT NULL,
    is_complete  BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE findings (
    id           TEXT NOT NULL,
    scan_id      TEXT NOT NULL REFERENCES scans(scan_id),
    rule_id      TEXT NOT NULL,
    severity     TEXT NOT NULL,
    category     TEXT NOT NULL,
    file_path    TEXT NOT NULL,
    start_line   INTEGER NOT NULL,
    fingerprint  TEXT NOT NULL,
    title        TEXT NOT NULL,
    reach_status TEXT,
    reach_conf   TEXT,
    owner_team   TEXT,
    owner_email  TEXT,
    PRIMARY KEY (id, scan_id)
);

CREATE TABLE attack_paths (
    id            TEXT NOT NULL,
    scan_id       TEXT NOT NULL REFERENCES scans(scan_id),
    finding_id    TEXT NOT NULL,
    entrypoint_id TEXT NOT NULL,
    path_json     TEXT NOT NULL,
    confidence    TEXT NOT NULL,
    explain       TEXT NOT NULL,
    PRIMARY KEY (id, scan_id)
);

CREATE TABLE node_locations (
    node_id    TEXT NOT NULL,
    scan_id    TEXT NOT NULL REFERENCES scans(scan_id),
    file_path  TEXT NOT NULL,
    start_line INTEGER,
    end_line   INTEGER,
    PRIMARY KEY (node_id, scan_id)
);

CREATE TABLE entrypoints (
    id         TEXT NOT NULL,
    scan_id    TEXT NOT NULL REFERENCES scans(scan_id),
    node_id    TEXT NOT NULL,
    kind       TEXT NOT NULL,
    confidence TEXT NOT NULL,
    evidence   TEXT,
    PRIMARY KEY (id, scan_id)
);

-- Performance indexes
CREATE INDEX idx_findings_scan      ON findings(scan_id);
CREATE INDEX idx_findings_file      ON findings(file_path, start_line);
CREATE INDEX idx_findings_severity  ON findings(severity, scan_id);
CREATE INDEX idx_findings_owner     ON findings(owner_team, scan_id);
CREATE INDEX idx_findings_fp        ON findings(fingerprint);
CREATE INDEX idx_attack_paths_finding ON attack_paths(finding_id, scan_id);
CREATE INDEX idx_scans_git_sha      ON scans(git_sha);
CREATE INDEX idx_scans_timestamp    ON scans(timestamp DESC);
```

### 7.3 Store size estimates

| Metric | Small (100K LOC) | Medium (2M LOC) | Large (20M LOC) |
|--------|-----------------|-----------------|-----------------|
| Findings per scan | 500 | 10K | 100K |
| Attack paths per scan | 2K | 40K | 400K |
| `index.db` per scan | 2MB | 40MB | 400MB |
| `findings.msgpack` | 1MB | 20MB | 200MB |
| 50-scan retention | 100MB | 2GB | 20GB |

At 20GB (50 scans, 20M LOC), QUICK scans retain findings only (no attack paths) and FULL scans use msgpack + zstd compression.

### 7.4 Query performance targets

| Query | P50 | P99 |
|-------|-----|-----|
| `get_finding(id)` | 1ms | 5ms |
| `list_findings(severity=CRITICAL)` | 5ms | 20ms |
| `get_finding_attack_paths(id)` | 2ms | 10ms |
| `diff_scans(base, head)` | 50ms | 200ms |
| `venruk attack-path` render | 10ms | 50ms |
| `venruk why <file>:<line>` | 5ms | 20ms |

Achievable with WAL mode SQLite and the index structure above.

---

## Part VIII — Thread Safety

### 8.1 Write path

The scan pipeline acquires an **exclusive write lock** on `index.db` for the index update phase. Concurrent scans on the same repository are prevented by `.venruk/scan.lock`.

### 8.2 Read path

SQLite WAL mode enables **concurrent reads with no blocking**. All CLI commands (read-path) can run simultaneously without locking contention.

### 8.3 Dashboard and pipeline coexistence

The dashboard process reads from `index.db` as a reader. The scan pipeline and dashboard can run simultaneously without conflict (WAL mode).

### 8.4 CI/CD parallel builds

Multiple `venruk scan` jobs on the same checkout write to uniquely-identified artifact directories (`.venruk/scans/<scan_id>/`) without conflict. The index update is serialized via the process lock.

---

## Part IX — Future Dashboard Compatibility

### 9.1 Dashboard reads from IntelligenceStore

Today: `CACHE_PATH = Path(os.getcwd()) / ".venruk" / "cache.json"` — hardcoded, not portable.

GA-4: `DashboardServer(store=IntelligenceStore(root=project_root))` — the dashboard's `/api/findings`, `/api/metrics`, and `/api/sync` endpoints become thin wrappers over `IntelligenceStore` queries. The `delete all + re-insert` sync pattern is eliminated.

### 9.2 Dashboard timeline view

The multi-scan store enables a new dashboard capability: **finding timeline**. For each finding (by fingerprint), the dashboard shows:
- First introduced scan
- Current status
- Severity trajectory over time
- Ownership history

Impossible with today's single-blob cache.

### 9.3 WebSocket live updates

When a scan completes, the pipeline emits an event via file watch (`inotify`/`FSEvents`) on `.venruk/scans/latest`. No polling required.

---

## Part X — Cloud Synchronization

### 10.1 Push/pull model

```
venruk store push [--scan <id>]    # upload scan artifact to cloud
venruk store pull [--project <id>] # download latest scan from cloud
venruk store sync                  # bidirectional sync
```

Scan artifacts are immutable files identified by content hash — maps directly to object storage (S3, GCS, Azure Blob).

### 10.2 Multi-repository aggregation

```
venruk aggregate \
  --repos /org/repos.txt \
  --output /org/venruk-central/index.db
```

Merges per-repository `index.db` files into a cross-repository index. Enables queries like "show all CRITICAL findings across all repos owned by team X."

---

## Part XI — Versioning Strategy

### 11.1 Intelligence schema version

GA-4 is `intelligence_schema = "4.0"`. Stored in `index.db`:

```sql
CREATE TABLE store_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
INSERT INTO store_meta VALUES ('intelligence_schema', '4.0');
INSERT INTO store_meta VALUES ('venruk_version', '1.0.0');
INSERT INTO store_meta VALUES ('created_at', '2026-06-25T00:00:00Z');
```

### 11.2 Forward and backward compatibility

- **Tool newer than store**: offer migration (`venruk store migrate`)
- **Tool older than store**: hard error with upgrade instructions — never silently misread
- **Per-artifact schema**: each scan artifact embeds its own version in `manifest.json`

### 11.3 Deprecation schedule

| Component | Status in GA-4 | Removal |
|-----------|---------------|---------|
| `cache.json` single-blob | Deprecated; still written for backward compat | GA-5 |
| `attack_path_loader.py` low-level API | Deprecated; replaced by `IntelligenceStore` | GA-5 |
| 8-char `scan_id` truncation | Removed; replaced by 24-char deterministic hash | GA-4 |
| `ScanResult.to_dict()` without `from_dict()` | `from_dict()` added in GA-4A | — |

---

## Part XII — Required Schema Changes

Only **additive** changes. No breaking changes.

| Change | Required for | Priority |
|--------|-------------|----------|
| `ScanResult.from_dict()` | Store read path (reconstruct from disk) | GA-4A blocker |
| `Finding.to_dict()` — add `metadata` key | Reachability in persisted findings | GA-4A blocker |
| `ScanManifest` dataclass | New; no migration needed | GA-4A |
| 24-char `scan_id` | Multi-scan identity | GA-4C |
| No changes to `attack_paths.v1` | Already correct | — |

---

## Part XIII — Required New Modules

```
src/venruk/
├── store/                          # GA-4: new top-level package
│   ├── __init__.py
│   ├── intelligence_store.py       # IntelligenceStore facade
│   ├── index_builder.py            # scan artifact → index.db writer
│   ├── scan_writer.py              # replaces ScanService persistence
│   ├── scan_reader.py              # artifact deserialization
│   ├── staleness.py                # StaleReason detection
│   ├── gc.py                       # garbage collection / retention
│   ├── migrations/
│   │   ├── m_3x_to_4_0.py         # cache.json → store migration
│   │   └── registry.py
│   └── sync/                       # cloud sync (GA-4D)
│       ├── push.py
│       └── pull.py
└── cli/commands/
    ├── store.py                    # venruk store (status, migrate, gc, push, pull)
    └── diff.py                     # venruk diff
```

**Not new** (unchanged): `reachability_analyzer.py`, `sarif.py`, `correlation.py`, `attack_path_loader.py` (kept as internal deprecated API).

---

## Part XIV — Public CLI UX

### 14.1 New commands

```bash
# Store management
venruk store status               # show store health, last scan, staleness
venruk store migrate              # upgrade schema 3.x → 4.0
venruk store gc                   # garbage collect old scans
venruk store push [--scan <id>]   # sync to cloud
venruk store pull                 # fetch latest from cloud

# Intelligence queries (new, no scan required)
venruk diff [--base <ref>] [--head <ref>]
venruk history [--finding <id>]   # show finding across scans
venruk surface                    # show attack surface (entrypoints)
venruk coverage                   # show analysis coverage and gaps
```

### 14.2 Existing commands — behavior changes

```bash
# These commands NO LONGER rebuild the graph:
venruk attack-path <id>    # reads index.db  (was: rebuild + reanalyze)
venruk why <file>:<line>   # reads index.db  (was: rebuild + reanalyze)
venruk explain <id>        # reads index.db + AI  (was: rebuild + AI)
venruk owner <file>        # reads index.db  (was: rebuild)

# Staleness-aware scan
venruk scan --if-stale     # only scan when store is stale
venruk ci review-pr --use-store  # use store if git SHA matches
```

### 14.3 Staleness UX pattern

All read commands follow this pattern when results are not current:

```
venruk attack-path finding-abc123

⚠  Showing results from scan 3f8a2c91 (2 hours ago).
   14 uncommitted files not included. Run `venruk scan` to refresh.
   Confidence: HIGH (last FULL scan, git dirty)

Attack Path: api/handler.py → ... → vuln.py:42
...
```

When the store is missing entirely:

```
venruk attack-path finding-abc

No intelligence store found.
Run `venruk scan` to build the store, then retry.
```

**GA-4 CLI contract: any intelligence query that does not require a scan must complete in under 100ms on a 20M LOC codebase.**

---

## Part XV — Failure Modes and Resilience

### 15.1 Store corruption

`index.db` integrity checked via `PRAGMA integrity_check` on every open:

```
⚠  Intelligence store is corrupted (index.db integrity check failed).
   Run `venruk store rebuild` to regenerate from scan artifacts.
   Scan artifacts in .venruk/scans/ are unaffected.
```

Scan artifacts are always the source of truth. `index.db` is a derived index — always rebuildable.

### 15.2 Partial write failure

```
Write to .venruk/scans/<scan_id>.tmp/
  → all files written and fsync'd
  → atomic rename to .venruk/scans/<scan_id>/
  → update index.db
  → update latest symlink atomically
```

A crashed write leaves only `.tmp/`. On next startup `.tmp/` directories are cleaned up automatically.

### 15.3 Schema version mismatch

```
venruk attack-path finding-abc

✗  Intelligence store requires venruk >= 1.2.0 (store schema 5.0).
   Current version: 1.0.0.
   Upgrade venruk or use `venruk store pull --compat=4.0`.
```

### 15.4 Concurrent scan race

If two `venruk scan` processes start simultaneously:

```
⚠  Another scan is in progress (pid 18472, started 30s ago).
   Wait for it to complete? [Y/n]
```

### 15.5 Disk full during write

The scan writer checks available disk space before the write phase. If insufficient space exists, the scan aborts cleanly without writing a partial artifact.

---

## Part XVI — Phased Implementation Roadmap

### GA-4A — Intelligence Store Foundation

**Goal:** Write path writes to the structured store. Basic read path exists.  
**Duration:** 2–3 weeks

**Prerequisites (must complete first):**
- `ScanResult.from_dict()` — required for store read path (F-V1-5)
- `Finding.to_dict()` metadata inclusion — required for reachability in persisted findings (F-V1-1)

**Deliverables:**
- `ScanManifest` dataclass + `manifest.json` writer
- `ScanWriter` — replaces `ScanService.persist()` for new artifact format
- `.venruk/scans/<scan_id>/` artifact directory structure
- `IndexBuilder` — ingests scan artifacts into `index.db`
- Atomic scan directory write (rename-based)
- `venruk store status` command
- `venruk store migrate` (reads `cache.json`, seeds `index.db`)
- `cache.json` still written in parallel (full backward compatibility)

**GA-4A does not break anything.** All existing commands continue using `cache.json`.

---

### GA-4B — Read Path Migration

**Goal:** CLI intelligence commands use `IntelligenceStore` instead of rebuilding the graph.  
**Duration:** 2–3 weeks

**Deliverables:**
- `IntelligenceStore` facade (full interface)
- `attack_path.py` — reads from `IntelligenceStore`
- `venruk why` — reads from `IntelligenceStore`
- `venruk explain` — reads from `IntelligenceStore`
- `venruk owner` — reads from `IntelligenceStore`
- Staleness detection and banner display
- `venruk scan --if-stale` flag
- Performance benchmarks against P50/P99 targets

**GA-4B is the milestone where commands stop rebuilding the graph.**

---

### GA-4C — Multi-Scan and Diff

**Goal:** Retain multiple scans, enable temporal intelligence.  
**Duration:** 1–2 weeks

**Deliverables:**
- 24-char deterministic `scan_id`
- Retention policy enforcement (`venruk store gc`)
- `venruk diff` command
- `venruk history --finding <id>`
- `venruk surface` (attack surface view)
- Dashboard integration with `IntelligenceStore`
- Dashboard severity casing fix (F-V1-2)
- Dashboard composite PK fix (F-V1-3)

---

### GA-4D — Cloud Sync and Multi-Repository

**Goal:** Share intelligence across machines and repositories.  
**Duration:** 3–4 weeks

**Deliverables:**
- `venruk store push` / `venruk store pull`
- Object storage backend (S3/GCS/Azure Blob)
- `venruk aggregate` for multi-repository index
- Cross-repository finding query
- `venruk ci review-pr --use-store`
- `venruk coverage` command

---

### GA-4E — AI Copilot Read Layer

**Goal:** The AI layer reads from `IntelligenceStore`, not from scan output.  
**Duration:** 2–3 weeks

**Deliverables:**
- AI Copilot queries: "What is my riskiest service?", "Who owns this attack path?"
- `IntelligenceStore` as AI context provider
- Attack path context injection for AI explanations
- Fix Agent reads reachability before generating fixes
- Learning Layer stub: record AI fix outcomes per finding

This connects directly to the strategic sequence from `AdvancedPlanning.txt`:
```
Ownership → Copilot → Fix Agent → Validation → Learning Layer
```

---

## Part XVII — Migration Strategy

### 17.1 Non-destructive migration from cache.json

`venruk store migrate` reads the existing `cache.json` and seeds the store:

```
Step 1: Read .venruk/cache.json
Step 2: Construct synthetic ScanManifest:
         scan_id    = sha256(cache.json content)[:24]
         timestamp  = cache.json mtime
         scan_mode  = "UNKNOWN" (legacy)
         git_sha    = null (unknown)
Step 3: Write scan artifact to .venruk/scans/<scan_id>/
Step 4: Index into index.db
Step 5: Set latest symlink
Step 6: Verify: `venruk store status` shows healthy
```

`cache.json` is never deleted during migration. It remains until `venruk store gc --purge-legacy`.

### 17.2 Zero-downtime upgrade

1. Install new venruk
2. Run `venruk scan` — automatically writes both `cache.json` and the new store
3. Run `venruk store status` — confirms store is healthy
4. All commands now use the store; `cache.json` becomes a deprecated parallel write

No manual migration step required for the common case.

---

## Part XVIII — Architecture Assumptions Challenged

**"SQLite is sufficient for 20M LOC."**  
At 400MB per `index.db` for the largest repositories with 50-scan retention, the store approaches 20GB. This is SQLite's documented limit territory but workable with WAL mode, proper indexes, and scan-scoped queries. At 500 simultaneous repositories, per-repository SQLite files are the correct decomposition — not a single global database.

**"Scan artifacts should use JSON."**  
At 100K findings × 20 fields, JSON is ~500MB uncompressed. MessagePack is 3–5× smaller with zero semantic change. The store uses msgpack for `findings` and `attack_paths`; JSON only for `manifest.json` (human-readable). Same trade-off as Git's pack files (binary) vs commit messages (text).

**"The read path should be synchronous."**  
For the AI Copilot use case, multiple intelligence queries may need parallelization. The `IntelligenceStore` API is synchronous for simplicity but uses connection pooling so parallel CLI calls don't serialize. Async deferred to GA-4E when the Copilot layer requires it.

**"One store per repository."**  
Multi-module monorepos may want per-module stores with a parent aggregate. Deferred to GA-4D. GA-4A–C use one store per repository root, correct for 90% of cases.

**"The store should live in `.venruk/`."**  
For CI/CD portability, `VENRUK_STORE_PATH` environment variable override is supported from GA-4A. This allows CI to store artifacts in a configurable artifact cache location.

---

## Summary Roadmap Table

| Milestone | Duration | Key Capability Unlocked |
|-----------|----------|------------------------|
| GA-4A | 2–3 weeks | Structured artifact store; zero regression |
| GA-4B | 2–3 weeks | Commands stop rebuilding the graph; < 50ms queries |
| GA-4C | 1–2 weeks | Multi-scan retention; `venruk diff`; dashboard fixed |
| GA-4D | 3–4 weeks | Cloud sync; multi-repo aggregation |
| GA-4E | 2–3 weeks | AI Copilot backed by store; Fix Agent reads reachability |

---

## Recommended First Steps Before Any GA-4 Code

1. **`ScanResult.from_dict()`** — ~30 lines in `models.py`. Required for the store read path. Without this the store cannot reconstruct a `ScanResult` from disk.

2. **`Finding.to_dict()` metadata inclusion** — 3-line change in `models.py`. Without this, every persisted finding loses its reachability metadata, making all read-path reachability queries return null.

Both are documented as V1 Should Fix items (F-V1-1, F-V1-5). They are **GA-4A blockers**. Implement them first, then build the store on top.

---

*End of GA-4 Phase 1 Architecture Proposal*  
*Next review: after GA-4A prerequisites (F-V1-1, F-V1-5) are implemented*
