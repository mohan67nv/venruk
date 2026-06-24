# Compose with CodeQL (ES5)

Import CodeQL SARIF into Venruk without replacing native scanners.

## Steps

1. Run CodeQL analysis in CI and upload SARIF artifact.
2. Ingest into Venruk:

```bash
venruk ingest codeql-results.sarif --format sarif --project-root .
venruk scan --external
```

3. Review merged findings in dashboard or `venruk scan --format json`.

## Notes

- SARIF is normalized via `scanners/external/sarif_normalizer.py`.
- Duplicate rule/file/line findings are deduplicated at ingest.
- Native Venruk reachability and governance layers still run on composed results.
