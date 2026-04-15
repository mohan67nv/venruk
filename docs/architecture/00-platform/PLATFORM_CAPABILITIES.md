# Platform Capabilities — Phase 5 Layers

**Status:** Living document  
**Last updated:** Sprint Wave B (P5-6 + P5-7 + P5-8)  
**Modules:** `venruk.specialists`, `venruk.governance`, `venruk.workflow`, `venruk.workspace`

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
| Suggested fix framework | `workflow/fixes.py` | ✅ P5-5 |
| Workflow APIs | `workflow/api.py` | ✅ P5-5 |

### Render targets

GitHub PR, GitHub Check, GitLab MR, CLI, Markdown, Dashboard, REST, IDE, SARIF, JSON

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
