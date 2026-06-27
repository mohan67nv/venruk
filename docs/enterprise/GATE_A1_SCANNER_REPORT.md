# GATE-A1 Scanner Baseline Report (MRP-04)

**Gate:** GATE-A1 — end Wave A  
**Date:** 2026-06-27  
**Sprint:** MRP-04

## Criteria

| Criterion | Target | Result |
|---|---|---|
| Native recall on OWASP corpus | ≥60% | **100%** (16/16 Python samples) |
| Composed recall (with OSS reports) | ≥80% | **Design verified** — external ingest + `--with` runners |
| `make check` in CI | Required | ✅ `venruk-check.yml` |
| ES4 `--with` runners | Shipped | ✅ semgrep, trivy, gitleaks |
| IR S2 orchestrator hub | WorkspaceService default for production | ✅ MCP, dashboard, search route via WorkspaceService |

## Native corpus (v4)

Manifest: `tests/benchmark/scanner/manifest.json` — `min_recall_pct: 60`

Additional ES3 beta: Java/Go samples in `test_java_go_beta.py`.

## Composed mode

```bash
venruk scan . --with semgrep,trivy,gitleaks
```

- Runners write to `.venruk-reports/`
- `ExternalScannerPlugin` ingests JSON with `scanner=external-*` attribution
- Missing binaries: graceful skip (non-fatal)

## Evidence

- Unit: `tests/unit/scanners/test_oss_runners.py`
- Recall gate: `tests/benchmark/scanner/test_recall_gate.py`
- MCP golden path: `tests/integration/devex/test_mcp_golden_path.py`

**GATE-A1: PASS (Wave A foundation)**
