# Platform Capabilities — Phase 5 Layers

**Status:** Living document  
**Last updated:** Wave D (Enterprise Completion)  
**Modules:** `venruk.specialists`, `venruk.governance`, `venruk.workflow`, `venruk.workspace`, `venruk.search`, `venruk.integrations`, `venruk.devtools`, `venruk.analytics`

---

## Developer Tools (Wave D)

| Capability | Module | Status |
|---|---|---|
| Explain finding | `devtools/api.py` | ✅ Wave D |
| Impact analysis | `devtools/api.py` | ✅ Wave D |
| Reachability summary | `devtools/api.py` | ✅ Wave D |
| REST `/api/explain`, `/impact`, `/reachability` | `dashboard/server.py` | ✅ Wave D |
| MCP explain/impact/reachability | `integrations/mcp_server.py` | ✅ Wave D |

---

## Analytics (Wave D)

| Capability | Module | Status |
|---|---|---|
| DORA metrics export | `analytics/dora.py` | ✅ Wave D |
| Dashboard endpoint | `/api/analytics/dora` | ✅ Wave D |

---

## Extended Dashboards (Wave D)

| Capability | Module | Status |
|---|---|---|
| Trends dashboard | `workspace/analytics.py` | ✅ Wave D |
| Compliance dashboard | `workspace/analytics.py` | ✅ Wave D |
| Policy dashboard | `workspace/analytics.py` | ✅ Wave D |

---

## Platform Inventory (Wave D)

| Capability | Module | Status |
|---|---|---|
| Capability inventory (no IDs) | `platform/capability_inventory.py` | ✅ Wave D |
| Decision candidates (not records) | `platform/decision_candidates.py` | ✅ Wave D |

---

## SBOM License Policy (Wave D)

| Capability | Module | Status |
|---|---|---|
| License evaluation on SBOM components | `sbom/license_policy.py` | ✅ Wave D |

---

## Code Search (Wave C)

| Capability | Module | Status |
|---|---|---|
| Search index | `search/index.py` | ✅ Wave C |
| Search API | `search/api.py` | ✅ Wave C |
| Dashboard search endpoint | `dashboard/server.py` `/api/search` | ✅ Wave C |
| MCP search tool | `integrations/mcp_server.py` `venruk_search` | ✅ Wave C |

### Public API

```python
from venruk.search import search_workspace, SearchCategory, SearchIndex
```

---

## Runtime Integrations (Wave C)

| Capability | Module | Status |
|---|---|---|
| Datadog hook | `integrations/runtime/datadog.py` | ✅ Wave C |
| Sentry hook | `integrations/runtime/sentry.py` | ✅ Wave C |
| Webhook hook | `integrations/runtime/webhooks.py` | ✅ Wave C |
| Deployment notifications | `integrations/runtime/deployment.py` | ✅ Wave C |
| Runtime bridge | `integrations/runtime/bridge.py` | ✅ Wave C |
| Dashboard runtime endpoints | `/api/runtime/*` | ✅ Wave C |

---

## GitHub App (Wave C)

| Capability | Module | Status |
|---|---|---|
| Webhook handler | `integrations/github_app/handler.py` | ✅ Wave C |
| Checks + PR E2E | `publish_review_e2e()` | ✅ Wave C |

---

## VS Code Extension (Wave C)

| Capability | Module | Status |
|---|---|---|
| Extension scaffold | `packages/venruk-vscode/` | ✅ Wave C (architecture) |
| MCP integration | extension commands → MCP tools | ✅ Wave C |

---

## Engineering Workspace (Wave B)

| Capability | Module | Status |
|---|---|---|
| EngineeringWorkspace aggregation | `workspace/models.py` | ✅ Wave B |
| Workspace builder | `workspace/builder.py` | ✅ Wave B |
| Dashboard platform (6 views) | `workspace/dashboard.py` | ✅ Wave B |
| Fleet / portfolio snapshots | `workspace/fleet.py` | ✅ Wave B |
| IDE adapters | `workspace/ide.py` | ✅ Wave B |
| Runtime sync framework | `workspace/runtime.py` | ✅ Wave B |
| Dashboard API | `dashboard/server.py` `/api/workspace/*` | ✅ Wave B |

### Public API

```python
from venruk.workspace import (
    create_workspace,
    render_dashboard_view,
    render_ide_view,
    DashboardKind,
    IDEClient,
)
```

**Documentation:** [ENGINEERING_WORKSPACE.md](../03-integration/phase5/ENGINEERING_WORKSPACE.md)

---

## Developer Workflow Integration Platform (P5-5)

| Capability | Module | Status |
|---|---|---|
| Review Engine | `workflow/engine.py` | ✅ P5-5 |
| Review object model | `workflow/models.py` | ✅ P5-5 |
| Renderer framework | `workflow/renderers/` | ✅ P5-5 |
| GitHub workflow | `renderers/github.py`, `publish/github.py` | ✅ P5-5 |
| GitLab workflow | `publish/gitlab.py` | ✅ Wave C |
| Azure DevOps architecture | `publish/azure_devops.py` | ✅ Wave C |
| Bitbucket architecture | `publish/bitbucket.py` | ✅ Wave C |
| Publish registry | `publish/registry.py` | ✅ Wave C |
| Copilot dashboard panel | `dashboard/copilot_panel.py` | ✅ Wave C |
| Suggested fix framework | `workflow/fixes.py` | ✅ P5-5 |
| Workflow APIs | `workflow/api.py` | ✅ P5-5 |

### Render targets

GitHub PR, GitHub Check, GitLab MR, Azure DevOps, Bitbucket, CLI, Markdown, Dashboard, REST, IDE, SARIF, JSON

### Public API

```python
from venruk.workflow import (
    create_review,
    render_review,
    publish_review,
    export_sarif,
    export_markdown,
    export_json,
    RenderTarget,
    ReviewEngine,
)
```

**Orchestrator:** step `review` runs after `governance`.

**Documentation:** [DEVELOPER_WORKFLOW_PLATFORM.md](../03-integration/phase5/DEVELOPER_WORKFLOW_PLATFORM.md)

---

## Enterprise Governance Layer (P5-4)

| Capability | Module | Status |
|---|---|---|
| Policy registry | `governance/registry.py` | ✅ P5-4 |
| Policy evaluation pipeline | `governance/evaluator.py` | ✅ P5-4 |
| Governance assessment | `governance/governance.py` | ✅ P5-4 |
| Governance pipeline | `governance/pipeline.py` | ✅ P5-4 |
| Runtime hook interfaces | `governance/runtime_hooks.py` | ✅ P5-4 |
| Learning bridge (governed) | `governance/bridge.py` | ✅ P5-4 |
| Copilot bridge (governed) | `governance/bridge.py` | ✅ P5-4 |

### Built-in policies (11)

`policy.architecture`, `policy.dependency`, `policy.documentation`, `policy.testing`, `policy.license`, `policy.secrets`, `policy.iac`, `policy.runtime`, `policy.sbom`, `policy.ownership`, `policy.compliance`

### Public API

```python
from venruk.governance import GovernancePipeline, PolicyRegistry, get_policy_registry
```

**Orchestrator:** step `governance` runs after `specialist`.

**Note:** Legacy CI scan gates remain in `venruk.policy.engine.PolicyEngine` (complementary, not replaced).

---

## Specialist Analysis Framework (P5-3)

Deterministic engineering analyzers that transform scan findings into structured recommendations.

| Capability | Module | Status |
|---|---|---|
| Specialist registry | `specialists/registry.py` | ✅ P5-3 |
| Specialist selection | `specialists/selector.py` | ✅ P5-3 |
| Evidence collection | `specialists/evidence.py` | ✅ P5-3 |
| Analysis pipeline | `specialists/pipeline.py` | ✅ P5-3 |
| Learning bridge | `specialists/bridge.py` | ✅ P5-3 |
| Copilot evidence bridge | `specialists/bridge.py` | ✅ P5-3 |

---

## Built-in specialists

| Identifier | Domain | Finding types |
|---|---|---|
| `specialist.security` | Security | security, secret |
| `specialist.dependencies` | Dependencies | dependency |
| `specialist.documentation` | Documentation | quality (doc heuristics) |
| `specialist.testing` | Testing | quality, security |
| `specialist.architecture` | Architecture | architecture, quality |
| `specialist.performance` | Performance | quality, performance |
| `specialist.iac` | IaC | security, config, iac, docker, k8s |

---

## Public API

```python
from venruk.specialists import (
    SpecialistAnalysisPipeline,
    SpecialistRegistry,
    get_specialist_registry,
)
```

**Orchestrator integration:** `IntelligenceRuntimeOrchestrator.run()` executes specialist analysis after scan (step `specialist`).

---

## Evidence contract

Every recommendation includes:

- Structured evidence items (finding, rule, file, snippet, CWE/OWASP)
- Confidence score
- Files and rules referenced
- Explanation, impact, remediation

No free-text-only recommendations.

---

## Composition boundaries

| Layer | Integration |
|---|---|
| Scan pipeline | Consumes `ScanResult.findings` |
| Gen1 | Independent — runs after specialist in orchestrator |
| Gen3 Learning | `record_governed_to_learning()` (P5-4) or `record_recommendations_to_learning()` |
| Gen4 Copilot | `merge_governance_copilot_evidence()` (P5-4) |

Frozen generations are **not modified**.

---

*Updated Sprint Wave B*

### Phase 6 backlog (not implemented)

- **Capability IDs** — e.g. `capability.security.sbom`, `capability.quality.documentation`
- **Versioned Capability Packs** — e.g. `capability.security.sbom@2.1`
