# Dashboard Golden Path (MRP-03 / P3-S2)

**Finding:** P3-G3-04

## Flow

1. `venruk scan .` — populate Intelligence Store  
2. `export VENRUK_PROJECT_ROOT=/path/to/project`  
3. `venruk dashboard serve` (or uvicorn)  
4. Open `http://localhost:8000`  
5. API: `GET /api/workspace?project_root=...`  
6. API: `GET /api/workspace/dashboard/engineering?project_root=...`

## Qualification test

```bash
pytest tests/integration/devex/test_dashboard_golden_path.py -v
```

## Architecture note

Dashboard routes through `WorkspaceService.build()` (ADR-012) — orchestrator path, not raw pipeline bypass.

## Latency (medium-python-app)

Target < 3s for `/api/workspace` on medium fixture — measured in MRP-04 perf pass.
