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

---

## FND6 Sign-off — Foundation Complete

**Reviewed and signed off:** FND6 · `2026-06-30`

### Foundation sprint completion checklist

| Sprint | Gate | Status |
|--------|------|--------|
| FND1 | 12 SLOs defined as code, CI gate green | ✅ |
| FND2 | Storage tiers, residency enforcement, AES-256-GCM encryption | ✅ |
| FND3 | Auth scopes, rate limiting (RFC 9457), audit trail, GDPR endpoints | ✅ |
| FND4 | SSE events, scan CRUD, stale data policy, fleet materialization | ✅ |
| FND5 | Notification system, HMAC webhooks, shortcuts, brief scheduler | ✅ |
| FND6 | Future hooks stubbed, performance gates green, adversarial suite created | ✅ |

### Performance gate thresholds (CI build failures)

| SLO | Metric | Gate |
|-----|--------|------|
| Snapshot store read | p99 < 100 ms | `test_snapshot_store_read_p99` |
| Search index query | p99 < 200 ms | `test_search_index_p99` |
| Fleet portfolio read | p95 < 200 ms | `test_fleet_portfolio_summary_p95` |
| DiffEngine compute | p95 < 5000 ms | `test_diff_engine_p95` |
| Notification write | p95 < 50 ms | `test_notification_store_write_p95` |
| Trend forecast | p99 < 10 ms | `test_trend_forecast_p99` |

### Future hooks stubbed (Gen5–Gen9 extension points)

| File | Extension point | Target gen |
|------|----------------|-----------|
| `src/venruk/intelligence/engineering_memory.py` | `EngineeringMemoryStore.add_memory` / `EngineeringMemoryQuery.recall` | Gen5 |
| `src/venruk/intelligence/business_impact.py` | `estimate_business_impact` (heuristic → ML) | Gen6 |
| `src/venruk/intelligence/forecasting.py` | `forecast_metric` (linear regression → ARIMA/LSTM) | Gen9 |
| `src/venruk/platform/feedback.py` | `FindingFeedback.record` (append-only → online model training) | Gen9 |
| `src/venruk/intelligence/brief.py` | `DeterministicBriefProvider` → `AIAugmentedBriefProvider` | Gen6 |
