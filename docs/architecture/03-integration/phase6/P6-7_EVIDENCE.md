# P6-7 evidence — Marketplace foundation (W41–42)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E5

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Marketplace registry + manifest schema | `ecosystem/manifest.py`, `registry.py` | ✅ |
| Cryptographic plugin signing | `ecosystem/signing.py` (Ed25519) | ✅ |
| Connector certification pipeline | `ecosystem/certification.py` | ✅ |
| 4 certified connectors | backstage, jira, pagerduty, slack | ✅ |
| SIEM export connector | `integrations/siem_export.py` | ✅ |
| ADR-020 | `docs/adr/ADR-020-marketplace-connector-signing.md` | ✅ |

## Evidence bundle

- `phase6/evidence/p6-7-marketplace-certification.json`

## Environment (SIEM)

| Variable | Purpose |
|---|---|
| `VENRUK_SPLUNK_HEC_URL` | Splunk HEC endpoint |
| `VENRUK_SPLUNK_HEC_TOKEN` | Splunk HEC token |
| `DD_API_KEY` | Datadog logs intake |

## Tests

```bash
pytest tests/unit/ecosystem/test_marketplace_signing_p6_7.py \
  tests/unit/ecosystem/test_connector_certification_p6_7.py \
  tests/unit/integrations/test_siem_export_p6_7.py -v
```

## Exit criteria

4 certified connectors with signed manifests — verified in certification gate test.

## Next: P6-8

Marketplace UI in dashboard, custom rule SDK v1, rule pack publish workflow.
