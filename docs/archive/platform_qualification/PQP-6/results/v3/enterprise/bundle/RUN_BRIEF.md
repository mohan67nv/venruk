# PQP-6 Enterprise Review — Run Brief

**Version:** v3  
**Git SHA:** 1d13d0595b53da39aa2d56cc7c0993d230093759  
**Prompt source:** `OPUS_ENTERPRISE.md`

---

## Instructions

1. Paste this entire file into your review model.
2. Ask the model to produce `CTO_PRODUCT_REVIEW.md`.
3. Save output and ingest:

```bash
.venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py ingest \
  --category enterprise --model YOUR-MODEL --version v3 \
  --review /path/to/CTO_PRODUCT_REVIEW.md
```

---

## PROMPT

Enterprise CTO Review

You are acting as a Fortune 500 CTO evaluating whether your engineering organization should adopt Venruk.

Ignore implementation details.

Ignore code quality.

Review:

Product vision

Developer experience

Engineering workflows

Platform engineering

Enterprise value

Security value

Governance

Learning

Copilot

Review platform differentiation.

Compare with

GitHub

SonarQube

Semgrep

CodeQL

Snyk

Sourcegraph

Datadog

Evaluate:

Would enterprises buy this?

Would developers use it?

Would CTOs approve it?

Would platform teams deploy it?

Would security teams trust it?

Would this reduce engineering effort?

Would this become daily engineering software?

Would this replace existing workflows?

Identify

competitive strengths

competitive weaknesses

missing enterprise capabilities

roadmap risks

pricing risks

adoption risks

Produce

docs/platform_qualification/PQP-6/results-v1/CTO_PRODUCT_REVIEW.md


---

## CONTEXT (automated evidence)

# PQP-6 Context — Enterprise

Automated evidence collected at `2026-06-27T14:58:50.938781+00:00`. Git SHA: `1d13d0595b53da39aa2d56cc7c0993d230093759`.

## Evidence summary

```json
{
  "category": "enterprise",
  "checks": {
    "workflow_e2e": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -m pytest tests/integration/phase5/test_p55_e2e_workflow.py -q --tb=short",
      "exit_code": 0,
      "stdout": ".....                                                                    [100%]\n=============================== warnings summary ===============================\ntests/integration/phase5/test_p55_e2e_workflow.py: 25 warnings\n  /home/mnvgowda/MNVProjects/codeCTO/.venv/lib/python3.12/site-packages/pathspec/pathspec.py:326: DeprecationWarning: GitWildMatchPattern ('gitwildmatch') is deprecated. Use 'gitignore' for GitIgnoreBasicPattern or GitIgnoreSpecPattern instead.\n    patterns = [use_factory(__line) for __line in lines if __line]  # type: ignore[arg-type]\n\ntests/integration/phase5/test_p55_e2e_workflow.py: 25 warnings\n  /home/mnvgowda/MNVProjects/codeCTO/.venv/lib/python3.12/site-packages/pathspec/pattern.py:125: DeprecationWarning: GitWildMatchPattern ('gitwildmatch') is deprecated. Use 'gitignore' for GitIgnoreBasicPattern or GitIgnoreSpecPattern instead.\n    raw_regex, include = self.pattern_to_regex(pattern)\n\n-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html\n",
      "stderr": "",
      "duration_s": 4.754796
    },
    "capability_inventory": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -c from venruk.platform.capability_inventory import build_capability_inventory; import json; print(json.dumps([e.__dict__ for e in build_capability_inventory()], indent=2, default=str))",
      "exit_code": 0,
      "stdout": "[\n  {\n    \"name\": \"security.sast\",\n    \"category\": \"security\",\n    \"module\": \"venruk.scanners\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"security.sbom\",\n    \"category\": \"security\",\n    \"module\": \"venruk.sbom\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"security.governance\",\n    \"category\": \"security\",\n    \"module\": \"venruk.governance\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"review.github\",\n    \"category\": \"workflow\",\n    \"module\": \"venruk.workflow.publish.github\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"review.gitlab\",\n    \"category\": \"workflow\",\n    \"module\": \"venruk.workflow.publish.gitlab\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"review.azure\",\n    \"category\": \"workflow\",\n    \"module\": \"venruk.workflow.publish.azure_devops\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"review.bitbucket\",\n    \"category\": \"workflow\",\n    \"module\": \"venruk.workflow.publish.bitbucket\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"dashboard.fleet\",\n    \"category\": \"dashboard\",\n    \"module\": \"venruk.workspace.dashboard\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"dashboard.executive\",\n    \"category\": \"dashboard\",\n    \"module\": \"venruk.workspace.dashboard\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"dashboard.trends\",\n    \"category\": \"dashboard\",\n    \"module\": \"venruk.workspace.analytics\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"learning.trends\",\n    \"category\": \"learning\",\n    \"module\": \"venruk.learning\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"copilot.review\",\n    \"category\": \"copilot\",\n    \"module\": \"venruk.copilot\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"search.workspace\",\n    \"category\": \"search\",\n    \"module\": \"venruk.search\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"search.sourcegraph\",\n    \"category\": \"search\",\n    \"module\": \"venruk.integrations.sourcegraph\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"runtime.datadog\",\n    \"category\": \"runtime\",\n    \"module\": \"venruk.integrations.runtime\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"runtime.sentry\",\n    \"category\": \"runtime\",\n    \"module\": \"venruk.integrations.runtime\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"runtime.deployment\",\n    \"category\": \"runtime\",\n    \"module\": \"venruk.integrations.runtime\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"ide.vscode\",\n    \"category\": \"ide\",\n    \"module\": \"packages/venruk-vscode\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"ide.jetbrains\",\n    \"category\": \"ide\",\n    \"module\": \"packages/venruk-jetbrains\",\n    \"status\": \"scaffold\"\n  },\n  {\n    \"name\": \"devtools.explain\",\n    \"category\": \"devtools\",\n    \"module\": \"venruk.devtools\",\n    \"status\": \"active\"\n  },\n  {\n    \"name\": \"analytics.dora\",\n    \"category\": \"analytics\",\n    \"module\": \"venruk.analytics\",\n    \"status\": \"active\"\n  }\n]\n",
      "stderr": "",
      "duration_s": 0.103254
    }
  },
  "refs": {
    "competitive_matrix": true,
    "repository_matrix": true
  }
}
```

## Repository root

All paths in prompts are relative to: `/home/mnvgowda/MNVProjects/codeCTO`

