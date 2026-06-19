# Publish architecture (Phase 5)

**Status:** ACCEPTED  
**MRP Sprint:** MRP-06 / IR S5  
**Findings:** R-A-L-5, R-B-V1-3, R-B-XT-3 (partial)

## Canonical publish path

| Surface | Role | Module |
|---|---|---|
| **Workflow registry** | Canonical Review publish (PR comments, checks, merge status) | `venruk.workflow.publish.registry` |
| **GitHub workflow publisher** | GitHub Checks API + PR comments from `Review` objects | `venruk.workflow.publish.github.GitHubReviewPublisher` |
| **Copilot GitHub integration** | PR comments only — no Checks API | `venruk.copilot.integrations.github.GitHubPRIntegration` |

## Rules

1. **One Review object.** All publish paths render from `venruk.workflow.models.Review`, never from raw scan findings.
2. **Copilot does not duplicate Checks.** Copilot may post explanatory PR comments; check-run status is owned by `GitHubReviewPublisher.publish_check()`.
3. **Shared HTTP + auth.** Both GitHub paths use `HttpPublisherClient` and `resolve_github_token()` from `venruk.integrations.github_auth`.
4. **Rate limiting.** `WorkflowPublishRegistry` caches one `HttpPublisherClient` per publisher type so burst publishes respect `_min_interval_s`.

## Provider matrix

| Provider | PR comment | Status/check | Registry target |
|---|---|---|---|
| GitHub | ✅ workflow + copilot | ✅ workflow only | `RenderTarget.GITHUB_PR`, `GITHUB_CHECK` |
| GitLab | ✅ | ✅ pipeline status | `RenderTarget.GITLAB_MR` |
| Azure DevOps | ✅ | ✅ | `RenderTarget.AZURE_DEVOPS` |
| Bitbucket | ✅ | — | `RenderTarget.BITBUCKET` |

## Data flow

```
Scan → Specialist → Governance → ReviewEngine → Review
                                              ↓
                              WorkflowPublishRegistry.publish()
                                              ↓
                         GitHubReviewPublisher / GitLab / …
```

Copilot bypasses the registry for ad-hoc Q&A comments but uses the same HTTP client and token resolution.

## Tests

- `tests/unit/workflow/test_workflow_publishers.py` — registry + GitLab URL regression
- `tests/unit/workflow/test_publish_rate_limit.py` — shared client burst + copilot comment-only guard
