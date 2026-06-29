# Excluded Tests Register

**Owner:** Platform Engineering  
**Last updated:** 2026-06-27  

Every test excluded from `make check` / CI must be listed here. **No silent exclusions in Makefile without a row in this file.**

Gate definition: [scripts/ci/test-gate-paths.txt](../../scripts/ci/test-gate-paths.txt)  
Full suite: `pytest tests/` via `make check-full`

---

## Currently excluded from `test-gate`

| Test / suite | Reason | Owner | Re-enable milestone | Status |
|---|---|---|---|---|
| `tests/unit/intelligence/test_f_root_cause_dedup.py` | Pre-existing dedup logic drift vs frozen intelligence models | Intelligence | MRP-07 | Open |
| `tests/integration/test_cli.py::test_review_pr_command` | Requires full git remote + PR context not available in CI sandbox | Workflow | MRP-06 | Open |
| `tests/unit/intelligence/**` (bulk) | Not in gate scope; many failures from legacy naming/deps | Intelligence | MRP-07 | Open |
| `tests/integration/**` (except listed gate paths) | Full integration needs fixtures + network | Platform | MRP-06 | Open |
| `tests/unit/**` (except listed gate paths) | Progressive hardening — expand per MRP | Platform | MRP-05–08 | Open |

---

## Included in `test-gate` (reference)

These **must stay green** on every PR:

- `tests/unit/app/test_workspace_service.py`
- `tests/unit/workspace/test_workspace_foundation.py`
- `tests/unit/scanners/test_large_fixture_seeded.py`
- `tests/unit/scanners/test_oss_runners.py`
- `tests/unit/platform/test_capability_taxonomy.py`
- `tests/unit/integrations/test_mcp_server.py`
- `tests/unit/workflow/test_workflow_publishers.py`
- `tests/unit/plugins/test_loader_parity.py`
- `tests/integration/test_orchestrator_workspace_parity.py`
- `tests/integration/test_cli.py` (5 smoke tests only)
- `tests/integration/devex/**`

---

## Re-enable process

1. Fix the test or underlying code  
2. Add path to `scripts/ci/test-gate-paths.txt`  
3. Remove row from **Currently excluded** (or mark ✅ Done)  
4. Run `make check` and `make check-full`  
5. Update [TECHNICAL_DEBT.md](./TECHNICAL_DEBT.md) if related lint debt was cleared  

---

## Verification

```bash
# Scoped gate (CI)
make test-gate

# Full suite (local / nightly target)
make check-full
```
