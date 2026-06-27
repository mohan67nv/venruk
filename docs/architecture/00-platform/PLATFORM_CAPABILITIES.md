# Platform Capabilities — Phase 5 Layers

**Status:** Living document  
**Last updated:** Sprint P5-4  
**Modules:** `venruk.specialists`, `venruk.governance`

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

*Updated Sprint P5-4*

### Phase 6 backlog (not implemented)

- **Capability IDs** — e.g. `capability.security.sbom`, `capability.quality.documentation`
- **Versioned Capability Packs** — e.g. `capability.security.sbom@2.1`
