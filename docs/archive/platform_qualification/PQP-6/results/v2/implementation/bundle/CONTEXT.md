# PQP-6 Context — Implementation

Automated evidence collected at `2026-06-27T14:36:08.339285+00:00`. Git SHA: `5439ed4f25d72be837b0571660ff56c222459314`.

## Evidence summary

```json
{
  "category": "implementation",
  "checks": {
    "plugin_tests": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -m pytest tests/unit/test_plugins.py -q --tb=short",
      "exit_code": 0,
      "stdout": "...........                                                              [100%]\n",
      "stderr": "",
      "duration_s": 0.753271
    },
    "pipeline_stages": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -m pytest tests/unit/pipeline/ -q --tb=short",
      "exit_code": 0,
      "stdout": "........................................................................ [ 22%]\n........................................................................ [ 44%]\n........................................................................ [ 66%]\n........................................................................ [ 88%]\n.....................................                                    [100%]\n=============================== warnings summary ===============================\ntests/unit/pipeline/test_graph_stage.py::TestGraphStageRegression::test_attack_path_lookup_works_on_produced_graph\n  /home/mnvgowda/MNVProjects/codeCTO/tests/unit/pipeline/test_graph_stage.py:292: DeprecationWarning: KnowledgeGraph.find_attack_paths() is deprecated; use RiskStage attack_paths from ScanService.\n    paths = ctx.graph.find_attack_paths([\"file:src/api/app.py\"])\n\ntests/unit/pipeline/test_graph_stage.py: 45 warnings\ntests/unit/pipeline/test_p14_pipeline_observability.py: 40 warnings\ntests/unit/pipeline/test_p14a_truthful_status.py: 5 warnings\ntests/unit/pipeline/test_pipeline_integration.py: 65 warnings\ntests/unit/pipeline/test_stages.py: 35 warnings\n  /home/mnvgowda/MNVProjects/codeCTO/.venv/lib/python3.12/site-packages/pathspec/pathspec.py:326: DeprecationWarning: GitWildMatchPattern ('gitwildmatch') is deprecated. Use 'gitignore' for GitIgnoreBasicPattern or GitIgnoreSpecPattern instead.\n    patterns = [use_factory(__line) for __line in lines if __line]  # type: ignore[arg-type]\n\ntests/unit/pipeline/test_graph_stage.py: 45 warnings\ntests/unit/pipeline/test_p14_pipeline_observability.py: 40 warnings\ntests/unit/pipeline/test_p14a_truthful_status.py: 5 warnings\ntests/unit/pipeline/test_pipeline_integration.py: 65 warnings\ntests/unit/pipeline/test_stages.py: 35 warnings\n  /home/mnvgowda/MNVProjects/codeCTO/.venv/lib/python3.12/site-packages/pathspec/pattern.py:125: DeprecationWarning: GitWildMatchPattern ('gitwildmatch') is deprecated. Use 'gitignore' for GitIgnoreBasicPattern or GitIgnoreSpecPattern instead.\n    raw_regex, include = self.pattern_to_regex(pattern)\n\n-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html\n",
      "stderr": "",
      "duration_s": 8.21922
    },
    "enterprise_modules": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -m pytest tests/unit/enterprise/test_waved_modules.py -q --tb=short",
      "exit_code": 0,
      "stdout": ".....                                                                    [100%]\n",
      "stderr": "",
      "duration_s": 2.162859
    }
  },
  "src_python_files": 524,
  "test_files": 194
}
```

## Repository root

All paths in prompts are relative to: `/home/mnvgowda/MNVProjects/codeCTO`
