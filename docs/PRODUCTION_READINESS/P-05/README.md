# Sprint P-05 — Knowledge Workspace

**Status:** **IN PROGRESS** (started 2026-07-17)  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md) — read this first  
**Exit record:** *(create at sprint close)* `SPRINT_EXIT.md`  
**Master plan:** [§ P-05](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-05--knowledge-workspace)  
**Mock index:** [FRONTEND/MOCK_REGISTRY_MAP.md](../FRONTEND/MOCK_REGISTRY_MAP.md)  
**P-04 exit:** [P-04/SPRINT_EXIT.md](../P-04/SPRINT_EXIT.md)  
**Live status:** [01_LIVE_EXECUTION_STATUS.md](../01_LIVE_EXECUTION_STATUS.md)

---

## Sprint goal

Complete **Knowledge + Organization workspace surfaces** — blueprints, reports, passport, org drill-downs, face modes, onboarding, copilot chat, and **customer architecture graphs** (G-25). Closes registry mocks **M004–M011, M013–M016, M018–M019, M023–M029, M035** (18 surfaces).

**North-star:** Execute → Document loop + org portfolio visibility + Understand → Visualize (real dependency/architecture diagrams, not list placeholders).

---

## Wave 0 — Theme foundation *(parallel)*

| ID | Deliverable | Status |
|----|-------------|--------|
| T-01 | Registry motion v2 + visual tokens | ✅ Done |
| T-02 | Severity + chart CSS tokens | ✅ Done (obsidian/paper/editor-gray stub) |
| T-03 | `useMotionSignal()` hook | ◻ Planned |
| T-04 | Card interaction mixins | ◻ Planned |
| T-05 | Token audit CI | ◻ Planned |

See [THEME_ADDENDA_REGISTRY_VDS_MAP.md](../FRONTEND/THEME_ADDENDA_REGISTRY_VDS_MAP.md).

## Wave 1 — Organization + Knowledge shell *(active)*

| ID | Deliverable | Mock | Status |
|----|-------------|------|--------|
| K-01 | Organization portfolio panel | M010 | ✅ Done |
| K-02 | `/organization/projects` | M014 | ✅ Done |
| K-03 | `/organization/projects/:slug` overview | M015 | ✅ Done |
| K-04 | `/organization/people` | M011 | ✅ Done |
| K-05 | `/organization/reports` | M013 | ✅ Done |
| K-06 | `/organization/projects/:slug/scans` | M016 | ✅ Done |
| K-07 | Knowledge workspace home | M009 | ✅ Done |
| K-08 | `useCustomerSegment()` nav + tier gates | registry | ✅ Done |
| K-09 | Integration smoke | — | ✅ Done |

## Wave 2 — Diagram Generator (G-25)

| ID | Deliverable | Mock | Status |
|----|-------------|------|--------|
| DG-01 | `DiagramGenerator` + `DiagramSpec` | — | ✅ Done |
| DG-02 | Kinds: architecture, dependency, security | M004 | ✅ Done |
| DG-05 | BFF repository view payloads | M004 | ✅ Done |
| DG-04 | M004 interactive graph lenses | M004 | ✅ Done |
| DG-06 | `ImportGraph` → Knowledge Objects | — | ✅ Done |
| DG-07 | `venruk graph --kind` CLI | — | ✅ Done |

**Exit record:** [WAVE2_EXIT.md](./WAVE2_EXIT.md)

## Wave 3 — Day-One surfaces + polish *(in progress)*

| ID | Deliverable | Mock | Status |
|----|-------------|------|--------|
| K-10 | Onboarding wizard | M023 | ✅ Started |
| K-11 | Notifications center page | M025 | ✅ Started |
| K-12 | Copilot chat panel | M035 | ✅ Started — `/venruk-ai` (Venruk AI; `/copilot` alias) |
| K-13 | `/findings/:id` full page | M019 | ✅ Started — `/findings/detail?id=` |
| K-14 | Blueprint + passport drill-downs | M027, M028 | ✅ Started |
| K-15 | Face modes: Executive, Trends, Benchmarks | M005–M006, M018, M029 | ✅ Started |
| K-16 | Command palette overlay polish | M024 | ✅ Started |
| K-17 | Playwright E2E (org + knowledge + M004 lenses) | — | ✅ Started |

---

## Key paths

| Area | Path |
|------|------|
| Shell routing | `web/src/components/WorkspaceShell.tsx` |
| Platform placeholder | `web/src/components/platform/PlatformWorkspacePanel.tsx` |
| Org route (today) | `web/src/app/organization/page.tsx` → shell only |
| Knowledge route (today) | `web/src/app/knowledge/page.tsx` → shell only |
| Fleet BFF | `/v1/api/workspace/view/fleet` in `workspace_routes.py` |
| Knowledge product BFF | `routes/knowledge_routes.py`, `product/knowledge/` |
| Import graph | `scanners/architecture/import_graph.py` |
| Graph widget (placeholder) | `widgets/batch-bc/BatchBCWidgets.tsx` → `DependencyGraphWidget` |
| Registry authority | `FRONTEND/MOCK_REGISTRY.json` (M001–M039) |

---

## Verification (target at sprint exit)

```bash
make face-build
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
uv run pytest tests/unit/product/knowledge/ -q
uv run pytest tests/integration/devex/test_repository_graph_lenses.py -q
make face-e2e   # knowledge-org + M004 lens specs when K-17 lands
```

Wave 1 verify (target):

```bash
make face-build
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
```

---

## Exit targets (from live dashboard)

| Track | P-04 exit | P-05 target |
|-------|----------:|------------:|
| Frontend | 88% | 92% |
| Integration | 72% | 78% |
| Overall | 84% | 86% |

---

END
