# Phase 5 Enterprise Gap Audit — Reject-First

**Date:** 2026-06-27  
**Scope:** Wave D vs original `PHASE5_SPRINT_PLAN.md`

---

## Wave D resolutions

| # | Gap (from Final Gap Audit) | Resolution | Status |
|---:|---|---|---|
| 1 | Runtime incident→finding | `RuntimeCorrelator` | ✅ |
| 2 | Deploy SHA→scan snapshot | `snapshot_map.py` | ✅ |
| 3 | MCP explain/impact/reachability | `devtools/` + MCP tools | ✅ |
| 4 | REST /explain /impact /reachability | Dashboard API | ✅ |
| 5 | DORA export | `analytics/dora.py` | ✅ |
| 6 | Debt/hotspot dashboards | `workspace/analytics.py` | ✅ |
| 7 | Compliance/policy dashboards | TRENDS/COMPLIANCE/POLICY kinds | ✅ |
| 8 | SBOM license engine | `sbom/license_policy.py` | ✅ |
| 9 | Sourcegraph connector | `integrations/sourcegraph/` | ✅ |
| 10 | GitHub App JWT/install | `github_app/auth.py`, `install.py` | ✅ |
| 11 | Live Azure/Bitbucket POST | `HttpPublisherClient` | ✅ |
| 12 | GitLab full MR parity | pipeline status publish | ✅ |
| 13 | HTTP retry/rate-limit | `integrations/http_client.py` | ✅ |
| 14 | VS Code explain/impact/diagnostics | extension v0.2 | ✅ |
| 15 | JetBrains v0.1 scaffold | `packages/venruk-jetbrains/` | ✅ |
| 16 | Golden-path E2E | `test_waved_e2e.py` | ✅ |
| 17 | Capability inventory | `platform/capability_inventory.py` | ✅ |
| 18 | Decision candidates | `platform/decision_candidates.py` | ✅ |
| 19 | Jira syntax fix | `integrations/jira.py` | ✅ |

---

## V1 — process / Phase 6 (not RC1)

| # | Item | Bucket |
|---:|---|---|
| 1 | External pen test execution + remediation | Must-pause track |
| 2 | VS Code Marketplace publish (vsce submit) | Distribution |
| 3 | Copilot chat UI in dashboard | Frontend Phase 6 |
| 4 | Exec mobile PWA | Optional Enterprise |
| 5 | Decision Records | Phase 6 |
| 6 | Capability IDs / Packs / Marketplace | Phase 6 |

---

## Phase 6 candidates (record only)

- Decision Records (from Decision Candidates pipeline)
- Stable Capability IDs (from Capability Inventory)
- Elasticsearch/OpenSearch index
- GitHub App marketplace listing
- SOC2 observation period

---

## RC1 summary

**0**

---

*Enterprise Gap Audit — Wave D RC1 = 0*
