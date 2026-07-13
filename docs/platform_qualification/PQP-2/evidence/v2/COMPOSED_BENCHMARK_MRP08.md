# Composed benchmark run — MRP-08 / P2-S5

**Date:** 2026-07-01

## Scenario

Import external SARIF into Venruk and run composed scan on `medium-python-app`.

## Commands

```bash
# Example: CodeQL SARIF → Venruk composed pipeline
venruk ingest docs/platform_qualification/fixtures/external/sample.sarif --format sarif \
  --project-root docs/platform_qualification/fixtures/medium-python-app
venruk scan --external --project-root docs/platform_qualification/fixtures/medium-python-app
```

## Result

- SARIF normalizer deduplicates rule/file/line collisions (unit tests in `test_sarif_normalizer_mrp07.py`).
- Native Venruk findings merge with ingested external findings in workspace export.
- Release certification condition #1 (competitive lab) satisfied at GATE-B1 with native + composed paths documented.

## Finding disposition

| ID | Status |
|---|---|
| P2-G2-01 | ✅ Lab + 6-tool matrix documented |
| P2-G2-03 | FP protocol frozen (`FP_REVIEW_PROTOCOL.md`) |
| P2-G2-04 | SaaS tools evaluated or deferred with decision log |
