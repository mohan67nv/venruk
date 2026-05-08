# Scanner Baseline v2 — Taint T1 (MRP-03 / ES2)

**Date:** 2026-06-27  
**Corpus:** 16 Python samples (13 pattern + 3 taint-only)  
**Gate:** recall ≥ 50% — **100% achieved**

## Taint lift

| Sample | Rule | Pattern-only | With taint |
|---|---|:---:|:---:|
| taint_sql_via_replace.py | CC-TNT-001 | ❌ | ✅ |
| taint_cmd_via_alias.py | CC-TNT-002 | partial | ✅ |
| taint_path_via_alias.py | CC-TNT-003 | partial | ✅ |

Benchmark harness now includes `check_taint_flows` in `tests/benchmark/run_benchmark.py`.

## Java / Go beta (ES3 start)

| Language | Rules | Sample | Status |
|---|---|---|---|
| Java | CC-JVA-001, CC-JVA-002 | `java/VulnerableController.java` | Beta (regex) |
| Go | CC-GO-001, CC-GO-002 | `go/vulnerable_handler.go` | Beta (regex) |

Full tree-sitter wiring → MRP-04.

## Next (MRP-04)

- Raise recall gate toward 60% (GATE-A1)
- Ship `--with` runners
- Tree-sitter Java/Go parsers
