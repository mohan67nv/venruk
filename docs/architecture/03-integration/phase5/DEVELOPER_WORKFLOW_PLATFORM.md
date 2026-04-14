# Developer Workflow Integration Platform

**Sprint:** P5-5  
**Module:** `venruk.workflow`  
**Status:** Frozen (phase5-p5-5-v1.0.0)

---

## Purpose

The Developer Workflow Integration Platform connects Venruk intelligence to real developer workflows without recreating intelligence. Workflows consume **canonical Review objects** through interchangeable **renderers**.

```
Repository → Scanner → Rule Pack → Specialist → Governance → Review Engine → Review → Renderer → Workflow
```

---

## Design principles

1. **One review, many workflows** — GitHub, GitLab, CLI, Markdown, Dashboard, REST, IDE, SARIF share one Review object.
2. **Composition only** — Review Engine never scans, analyzes, governs, learns, or reasons.
3. **Provider-independent** — GitHub is the first implementation; renderers and publishers are swappable.
4. **Trust preserved** — PlatformVersion, Provenance, Confidence, Lifecycle, Scope, and content hash propagate to every export.

---

## Public API

```python
from venruk.workflow import (
    create_review,
    render_review,
    publish_review,
    export_sarif,
    export_markdown,
    export_json,
    RenderTarget,
    Review,
    ReviewEngine,
)
```

| Function | Description |
|---|---|
| `create_review(scan, governance_result)` | Build canonical Review from governed intelligence |
| `render_review(review, target)` | Render for CLI, Markdown, GitHub, SARIF, etc. |
| `publish_review(review, target, **kwargs)` | Post to GitHub PR comment or Check Run |
| `export_sarif(review)` | SARIF 2.1.0 export |
| `export_markdown(review)` | Markdown report |
| `export_json(review)` | JSON serialization |

---

## Render targets

| Target | Renderer | Output |
|---|---|---|
| `GITHUB_PR` | `GitHubPRRenderer` | PR review comment body |
| `GITHUB_CHECK` | `GitHubCheckRenderer` | Check Run payload |
| `GITLAB_MR` | `GitLabMRRenderer` | MR comment body |
| `CLI` | `CLIRenderer` | Terminal summary |
| `MARKDOWN` | `MarkdownRenderer` | Full markdown report |
| `DASHBOARD` | `DashboardRenderer` | Dashboard JSON widget |
| `REST` | `RESTRenderer` | REST API envelope |
| `IDE` | `IDERenderer` | Editor diagnostics |
| `SARIF` | `SARIFReviewRenderer` | SARIF document |
| `JSON` | `JSONRenderer` | Raw review JSON |

---

## GitHub integration

```python
from venruk.workflow import publish_review, RenderTarget

# PR comment (requires GITHUB_TOKEN)
publish_review(
    review,
    RenderTarget.GITHUB_PR,
    owner="org",
    repo="service",
    pr_number=42,
)

# Check Run
publish_review(
    review,
    RenderTarget.GITHUB_CHECK,
    owner="org",
    repo="service",
    head_sha="abc123",
)
```

Merge gate signal:

```python
from venruk.workflow.publish.github import GitHubReviewPublisher

status = GitHubReviewPublisher().merge_status(review)
# merge_allowed, requires_approval, blocked
```

---

## Orchestrator integration

`IntelligenceRuntimeOrchestrator.run()` executes step `review` after `governance`:

```
scan → specialist → governance → review → context → gen1 → gen2 → gen3
```

Result field: `IntelligenceRunResult.review_result`

---

## Suggested fixes

Infrastructure-only deterministic fix suggestions linked to recommendations. No autonomous code modification.

```python
review.suggested_fixes  # tuple[SuggestedFix, ...]
```

Each fix includes: `fix_id`, `affected_files`, `patch_hint`, `confidence`, `recommendation_id`, `finding_id`.

---

*Sprint P5-5 — Developer Workflow Integration Platform*
