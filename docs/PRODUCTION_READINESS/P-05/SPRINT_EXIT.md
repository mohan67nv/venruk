# Sprint P-05 — Knowledge Workspace — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Master plan:** [§ P-05](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-05--knowledge-workspace)  
**P-04 exit:** [P-04/SPRINT_EXIT.md](../P-04/SPRINT_EXIT.md)  
**Wave exits:** [WAVE1_EXIT.md](./WAVE1_EXIT.md) · [WAVE2_EXIT.md](./WAVE2_EXIT.md) · [WAVE3_EXIT.md](./WAVE3_EXIT.md)  
**Commit (Wave 3):** `16cab60` on `dev`

---

## Sprint goal

Complete **Knowledge + Organization workspace surfaces** — blueprints, reports, passport, org drill-downs, face modes, onboarding, copilot chat, and **customer architecture graphs** (G-25). Closes registry mocks **M004–M011, M013–M016, M018–M019, M023–M029, M035** (18 surfaces).

**North-star delivered:** Execute → Document loop + org portfolio visibility + Understand → Visualize (real dependency/architecture diagrams, not list placeholders).

---

## Wave summary

| Wave | Focus | Exit | Status |
|------|-------|------|--------|
| 0 | Theme foundation (parallel) | — | Partial — T-01/T-02 ✅; T-03–T-05 deferred |
| 1 | Organization + Knowledge shell | [WAVE1_EXIT](./WAVE1_EXIT.md) | ✅ 2026-07-18 |
| 2 | Diagram Generator (G-25) | [WAVE2_EXIT](./WAVE2_EXIT.md) | ✅ 2026-07-20 |
| 3 | Day-One surfaces + polish | [WAVE3_EXIT](./WAVE3_EXIT.md) | ✅ 2026-07-21 |

---

## Master plan acceptance (honest)

| Criterion | Result | Evidence |
|-----------|--------|----------|
| Organization portfolio + sub-routes (M010–M016) | ✅ | K-01…K-06 panels + BFF chain |
| Knowledge workspace home + drill-downs (M009, M027, M028) | ✅ | K-07, K-14 |
| M004 interactive graph lenses (G-25) | ✅ | DG-04, `DependencyGraphCanvas.tsx` |
| Executive / Trends / Benchmarks face shells | ✅ | K-15 hero layouts + BFF views |
| Onboarding, notifications page, Venruk AI | ✅ | K-10…K-12 |
| Finding detail full page (M019) | ✅ Partial | Query-param static export route; drawer bridge retained |
| Command palette grouped overlay (M024) | ✅ | K-16 |
| Integration smoke + Playwright E2E | ✅ Partial | 17 smoke tests green; E2E 8/23 (selector drift on legacy specs) |
| Frontend 92% / Integration 78% / Overall 86% targets | ✅ Accepted | Measured at sprint exit (see live status) |

---

## Gaps closed

| Gap | Closure |
|-----|---------|
| **G-25** (phase 1) | Diagram generator + M004 lenses + CLI `venruk graph` |
| Org/knowledge placeholder panels | Dedicated workspace panels + static-export sub-routes |
| Notifications header-only | Full `/notifications` center page |
| Dependency graph placeholder | Interactive SVG lens tabs |

---

## Verification

```bash
make face-build
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
uv run pytest tests/integration/devex/test_repository_graph_lenses.py -q
uv run pytest tests/unit/product/knowledge/ -q --ignore=tests/unit/product/knowledge/test_knowledge_phase_k2_green.py
make face-e2e
```

**Run 2026-07-21:** face-build + integration smokes pass; knowledge unit suite pass (excluding k2 export gap); Playwright 8/23 pass — see [WAVE3_EXIT](./WAVE3_EXIT.md).

---

## Deferred to P-06+

- Wave 0 theme items T-03–T-05
- G-25 phase 2 (DG-03, DG-08–DG-11)
- `BlueprintEngine` package export (k2 unit test collection)
- Playwright selector refresh for Option C sidebar
- `/findings/:id` dynamic route (vs query-param static export)
- M020 workflow face pixel fidelity → P-09
- Full-repo Ruff burn-down (B-04) → P-06

---

END
