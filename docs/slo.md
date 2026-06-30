# Venruk Service Level Objectives (FND1)

**Status:** Foundation FND1 · SLOs as code  
**Source of truth:** `src/venruk/platform/slo.py`  
**Instrumentation:** `src/venruk/platform/observability.py`

---

## SLO catalog

| Name | Description | Metric | Tier | Target | Window | Error budget | Owner |
|------|-------------|--------|------|--------|--------|--------------|-------|
| workspace_view_cached | Workspace view API — cache hit | venruk.api.workspace.view.latency | p95 | 200 ms | 7 d | 0.5% | face |
| workspace_view_cold | Workspace view API — cache miss | venruk.api.workspace.view.latency | p99 | 2000 ms | 7 d | 1.0% | face |
| diff_computation | DiffEngine.compute ≤ 100k LOC | venruk.workspace.diff.latency | p95 | 5000 ms | 30 d | 2.0% | workspace |
| pr_comment_delivery | PR comment generation | venruk.pr.comment.delivery.latency | p95 | 60 s | 30 d | 2.0% | workflow |
| scan_small_repo | Scan — &lt; 10k LOC | venruk.scan.pipeline.latency | p95 | 30 s | 30 d | 2.0% | compute |
| scan_medium_repo | Scan — 10k–100k LOC | venruk.scan.pipeline.latency | p95 | 120 s | 30 d | 2.0% | compute |
| scan_large_repo | Scan — &gt; 100k LOC | venruk.scan.pipeline.latency | p95 | 600 s | 30 d | 5.0% | compute |
| sarif_export | SARIF export ≤ 10k findings | venruk.export.sarif.latency | p95 | 10 s | 30 d | 2.0% | reports |
| fleet_portfolio_summary | Fleet portfolio read | venruk.fleet.portfolio.latency | p95 | 200 ms | 7 d | 1.0% | fleet |
| api_availability | BFF API availability | venruk.api.availability | p99 | 99.5% | 30 d | 0.5% | platform |
| snapshot_integrity | Snapshot content_hash verify | venruk.store.snapshot.integrity | p99 | 100% | 7 d | 0% | store |
| scanner_recall | OWASP benchmark recall | venruk.benchmark.recall | p95 | 60% | 7 d | 0% | compute |

---

## Error budget

```
error_budget_seconds = window_days × 86400 × (error_budget_pct / 100)
```

When a team exhausts its error budget for a rolling window, **freeze feature work** on that domain and run a reliability sprint until budget recovers.

---

## Measurement

- Latency SLOs: OpenTelemetry histograms in `observability.py`, tagged with `slo=<name>`.
- Workspace view: separate `workspace_view_cached` vs `workspace_view_cold` via read-model cache hit.
- Snapshot reads: `venruk.snapshot.read.latency` on `SnapshotStore.load` / `load_latest`.
- Integrity: `venruk platform verify-snapshots` (daily) → `venruk.snapshot.hash_ok` gauge.
- Availability: BFF middleware records `venruk.api.error_rate` on 5xx responses.
- CI validates definitions: `tests/unit/platform/test_slo_definitions_green.py`.

---

## Enterprise SLA mapping

Enterprise tier **99.9% uptime SLA** is backed by `api_availability` and store integrity SLOs. Latency commitments map 1:1 to the table above per product tier documentation (Foundation FND3).
