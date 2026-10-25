# P6-8 evidence — Marketplace GA + custom rules (W43–44)

**Date:** 2026-07-01  
**Branch:** `dev`  
**Epic:** P6-E5, P6-E6

## Deliverables

| Work | Evidence | Status |
|---|---|---|
| Marketplace UI API | `/api/marketplace/connectors` enable/disable | ✅ |
| Custom rule SDK v1 | `scanners/rulepack/sdk.py` | ✅ |
| Rule pack publish workflow | `scanners/rulepack/publish.py` | ✅ |
| Partner channel docs | `docs/enterprise/PARTNER_CHANNEL_DEPLOY_GUIDE.md` | ✅ |
| ADR-021 | `docs/adr/ADR-021-custom-rule-sdk-marketplace-ga.md` | ✅ |

## Dashboard API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/marketplace/connectors` | List connectors + enabled state |
| POST | `/api/marketplace/connectors/{id}/enable` | Enable certified connector |
| POST | `/api/marketplace/connectors/{id}/disable` | Disable connector |
| GET | `/api/marketplace/rule-packs` | List published signed rule packs |

## Tests

```bash
pytest tests/unit/dashboard/test_marketplace_api_p6_8.py \
  tests/unit/scanners/rulepack/test_custom_rule_sdk_p6_8.py \
  tests/unit/scanners/rulepack/test_rule_pack_publish_p6_8.py -v
```

## Next: P6-9

Outcome benchmark dataset, Enterprise dashboard widget, ISO 27001 gap assessment.
