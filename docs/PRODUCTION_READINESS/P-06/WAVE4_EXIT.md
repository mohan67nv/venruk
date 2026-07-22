# P-06 Wave 4 — API standards + platform ops — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-21  
**Start:** [WAVE4_START.md](./WAVE4_START.md)  
**Wave 5 start:** [WAVE5_START.md](./WAVE5_START.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| H-13 | RFC 9457 errors + correlation ID on `/v1/api/*` | `platform/problem_details.py`, `dashboard/enterprise.py` |
| H-14 | OpenAPI sync | `docs/api/openapi_v1.json` |
| H-15 | Per-tenant rate limiting on v1 BFF | `platform/rate_limit.py` |
| H-16 | Query engine `find_modules` + `repository_search` | `intelligence/query/engine.py` |
| H-17 | Worker retry / DLQ visibility | `platform/queue_backend.py`, BFF `platform_routes.py` |
| H-18 | Platform ops face mode M012 | `PlatformOpsPanel.tsx`, `usePlatformOpsHealth.ts` |

---

## Verification (green at exit)

```bash
uv run pytest tests/unit/platform/test_api_standards_wave4_green.py \
  tests/unit/app/test_worker_dlq_wave4_green.py \
  tests/integration/devex/test_platform_wave4_smoke.py \
  tests/unit/intelligence/query/test_engine_green.py -q
make lint-gate format-check-gate
```

---

END
