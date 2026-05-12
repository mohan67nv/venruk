# Integration Catalog — Wave A (MRP-01)

**ADR:** [ADR-011 OSS Integration Hub](../adr/ADR-011-oss-integration-hub.md)  
**Updated:** 2026-06-27

Venruk composes best-in-class OSS scanners; native baseline must stand alone (ADR-010).

---

## Tier 1 — Scanner runners (ES4)

| Integration | Type | CLI / API | Wave A status | Owner |
|---|---|---|---|---|
| Semgrep | SAST | `--with semgrep` | ✅ Shipped MRP-04 | MR-E02 |
| Trivy | SCA / container | `--with trivy` | ✅ Shipped MRP-04 | MR-E02 |
| Gitleaks | Secrets | `--with gitleaks` | ✅ Shipped MRP-04 | MR-E02 |
| CodeQL | SAST | SARIF import | Wave B MRP-07 | MR-E02 |
| SonarQube | SAST | Scanner + SARIF | Lab bootstrap MRP-01 | MR-E19 |

---

## Tier 2 — Workflow publishers (IR S0 verified MRP-01)

| Integration | Endpoint | Regression test |
|---|---|---|
| GitHub PR / Check | REST v3 | `test_workflow_publishers.py` |
| GitLab MR + commit status | `/statuses/{sha}` | `test_gitlab_publish_pipeline_status_url` |
| Azure DevOps | PR thread + status | ✅ |
| Bitbucket | PR comment | ✅ |

---

## Tier 3 — IDE & agent surfaces

| Integration | Protocol | Wave A status |
|---|---|---|
| MCP server | tools/list + tools/call | S0 verified — `venruk_policy_evaluate` in catalog |
| VS Code extension | LSP / commands | MRP-02 |
| JetBrains plugin | — | MRP-10 |
| REST Intelligence API | OpenAPI | Existing |

---

## Tier 4 — Runtime & observability

| Integration | Hook | Wave |
|---|---|---|
| Datadog | RuntimeIntegrationBridge | B |
| Sentry | RuntimeIntegrationBridge | B |
| Webhooks | Generic ingest | B |
| DORA metrics | GitHub/GitLab API | B (MRP-07) |

---

## Competitive lab tools

See [qualification-lab/manifest.json](../platform_qualification/qualification-lab/manifest.json).

---

## Composition rules

1. Native findings always emitted; OSS findings merged with source attribution.  
2. No duplicate CWE without dedup key.  
3. `--with` failures are non-fatal (warn + continue).  
4. SARIF is the interchange format for external SAST (Wave B).
