# P-05 Wave 2 — Diagram Generator (G-25) — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-20  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Sprint:** P-05 Wave 2 (Wave 3 remains)

---

## Wave 2 deliverables

| ID | Deliverable | Mock | Status | Evidence |
|----|-------------|------|--------|----------|
| DG-01 | `DiagramGenerator` + `DiagramSpec` | — | ✅ | `product/knowledge/diagram_generator.py` |
| DG-02 | Kinds: architecture, dependency, security | M004 | ✅ | `PHASE1_DIAGRAM_KINDS`, mermaid + JSON export |
| DG-05 | BFF repository payloads | M004 | ✅ | `batch_b.py` → `dependency_graph_dto`, `/v1/api/workspace/view/repository` |
| DG-04 | M004 graph lens UI | M004 | ✅ | `DependencyGraphCanvas.tsx`, lens tabs + SVG graph |
| DG-06 | ImportGraph → Knowledge Objects | — | ✅ | `knowledge_objects.py` component topology |
| DG-07 | `venruk graph --kind` CLI | — | ✅ | `cli/commands/graph.py` |

## Verification

```bash
uv run pytest tests/unit/product/knowledge/test_diagram_generator.py -q
uv run pytest tests/integration/devex/test_repository_graph_lenses.py -q
uv run venruk graph . --kind dependency -f mermaid -o /tmp/deps.mmd
```

**Run 2026-07-20:** unit + integration graph lens tests pass.

## Deferred within P-05

- **Wave 3:** K-10…K-17 (onboarding, notifications, copilot, E2E)
- **G-25 phase 2:** DG-03 data/event/control flow kinds; DG-08 PNG/SVG render pipeline

---

END
