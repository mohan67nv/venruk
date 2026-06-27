# S0 Baseline Snapshot — IR Regression Gate (MRP-01)

**Date:** 2026-06-27  
**Sprint:** MRP-01  
**Scope:** Verify RC1 fixes from PQP-6 Implementation Review

---

## Verified fixes

| ID | Finding | Fix location | Test |
|---|---|---|---|
| R-B-RC1-1 | GitLab wrong `/approvals` endpoint | `src/venruk/workflow/publish/gitlab.py` | `test_gitlab_publish_pipeline_status_url` |
| R-B-RC1-2 | `venruk_policy_evaluate` missing from MCP catalog | `src/venruk/integrations/mcp_server.py` | `tests/unit/integrations/test_mcp_server.py` |
| R-B-V1-8 | CLI `info <path>` path argument | `src/venruk/cli/app.py` | `test_cli_info_with_path` |
| P3-G3-01 | `config show` alias missing | `src/venruk/cli/commands/config.py` | `test_config_show_command` |

---

## CLI golden path (PQP-3)

```bash
venruk info .
venruk info /path/to/project
venruk config show .
venruk config view .
```

---

## GitLab commit status contract

```
POST {gitlab_url}/api/v4/projects/{project_id}/statuses/{head_sha}
Body: { state, name, target_url, description }
```

---

## MCP catalog minimum (S0)

Tools that must appear in `mcp_tool_catalog()` and route via `invoke_tool()`:

- venruk_health  
- venruk_policy_evaluate  
- venruk_latest_scan  
- venruk_fleet_health  
- venruk_workspace  

---

## CI baseline

| Check | MRP-01 | MRP-02 target |
|---|---|---|
| `make check` on PR | Workflow added (venruk-check.yml) | Enforced gate |
| OWASP corpus pytest | `tests/benchmark/scanner/` | Expand corpus |
| Large fixture recall | seed_vulnerabilities.py | Full audit |

---

## Sign-off

MRP-01 S0 baseline: **ready for test verification** — run `make check` and update WAVE_A_EXECUTION.md.
