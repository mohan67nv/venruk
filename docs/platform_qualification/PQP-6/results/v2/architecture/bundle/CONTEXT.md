# PQP-6 Context — Architecture

Automated evidence collected at `2026-06-27T14:35:50.713389+00:00`. Git SHA: `5439ed4f25d72be837b0571660ff56c222459314`.

## Evidence summary

```json
{
  "category": "architecture",
  "checks": {
    "platform_boundary_tests": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -m pytest tests/unit/platform/core/ -q --tb=short",
      "exit_code": 0,
      "stdout": "........................................................................ [ 31%]\n........................................................................ [ 62%]\n........................................................................ [ 93%]\n................                                                         [100%]\n",
      "stderr": "",
      "duration_s": 2.604928
    },
    "pipeline_integration": {
      "command": "/home/mnvgowda/MNVProjects/codeCTO/.venv/bin/python -m pytest tests/integration/test_intelligence_pipeline.py -q --tb=short",
      "exit_code": 0,
      "stdout": ".....                                                                    [100%]\n",
      "stderr": "",
      "duration_s": 1.927278
    }
  },
  "frozen_doc_refs": [
    {
      "path": "docs/architecture/00-platform/PLATFORM_STATUS.md",
      "exists": true,
      "lines": 320
    },
    {
      "path": "docs/architecture/00-platform/PHASE_STATUS.md",
      "exists": true,
      "lines": 48
    },
    {
      "path": "docs/architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md",
      "exists": true,
      "lines": 361
    }
  ]
}
```

## Repository root

All paths in prompts are relative to: `/home/mnvgowda/MNVProjects/codeCTO`
