# P-06 Wave 4 — API standards + platform ops — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Wave 3 start:** [WAVE3_START.md](./WAVE3_START.md)

---

## Wave 4 goal

Standardize v1 BFF error contracts, extend rate limiting, complete query stubs, expose worker DLQ visibility, and ship M012 platform ops face mode.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| H-13 | RFC 9457 errors + correlation ID on `/v1/api/*` | ✅ |
| H-14 | OpenAPI sync (`docs/api/openapi_v1.json`) | ✅ |
| H-15 | Per-tenant rate limiting on v1 BFF | ✅ |
| H-16 | Query engine `find_modules` + `repository_search` | ✅ |
| H-17 | Worker retry / DLQ visibility | ✅ |
| H-18 | Platform ops face mode M012 | ✅ |

---

## Key paths

| Area | Path |
|------|------|
| Correlation + observability | `src/venruk/platform/http_middleware.py` |
| RFC 9457 + v1 rate limits | `src/venruk/dashboard/enterprise.py`, `platform/rate_limit.py` |
| OpenAPI | `docs/api/openapi_v1.json` |
| Query stubs | `src/venruk/intelligence/query/engine.py` |
| DLQ / worker | `src/venruk/platform/queue_backend.py`, `app/job_orchestrator.py` |
| Platform ops BFF | `src/venruk/dashboard/routes/platform_routes.py` |
| M012 UI | `web/src/components/platform/PlatformOpsPanel.tsx` |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_api_standards_wave4_green.py \
  tests/unit/app/test_worker_dlq_wave4_green.py \
  tests/integration/devex/test_platform_wave4_smoke.py \
  tests/unit/intelligence/query/test_engine_green.py -q
make lint-gate format-check-gate
```

---

END
