# P-05 Scope Graph — read this first

**Sprint:** Knowledge Workspace  
**Updated:** 2026-07-17  
**Rule:** Implement only nodes marked `required` or `gap`. Skip `done` unless fixing.

**Registry:** [`FRONTEND/MOCK_REGISTRY.json`](../FRONTEND/MOCK_REGISTRY.json) · [`MOCK_REGISTRY_MAP.md`](../FRONTEND/MOCK_REGISTRY_MAP.md)

---

## Exists today (do not re-read)

| Node | Path | State |
|------|------|-------|
| Platform shell | `WorkspaceShell.tsx`, 6 workspace paths | P-02 complete |
| `/organization`, `/knowledge` routes | `app/organization/page.tsx`, `app/knowledge/page.tsx` | Re-export `WorkspacePage` only |
| Platform placeholder | `PlatformWorkspacePanel.tsx` | EmptyState for non-engineering/execution |
| Engineering workspace | P-03 complete | Widget grid, scan SSE, exports |
| Execution workspace | P-04 complete | Queue, timeline, bridge |
| Fleet BFF | `GET /v1/api/workspace/view/fleet` | Data exists; no org UI |
| Repos list | `GET /api/workspace/repos` | Used by engineering selector |
| Knowledge product API | `knowledge_routes.py`, `product/knowledge/` | Objects, coverage, onboard — no gallery UI |
| Reports generator | `reports/generator.py`, `html.py` | Backend; no org reports UI |
| Import graph scanner | `import_graph.py` | Scan artifact; not wired to dashboard graph |
| DependencyGraphWidget | `BatchBCWidgets.tsx` | **PanelList placeholder** — not real graph |
| Notifications BFF | `notify_routes.py` → `/api/workspace/notifications` | Panel in header; no `/notifications` page |
| Mock registry merge | schema 2.0.0, 39 mocks | P-04 exit doc work |

---

## P-05 Wave 0 — Theme foundation *(parallel to Wave 1; registry-first)*

Claude addenda mapped in [THEME_ADDENDA_REGISTRY_VDS_MAP.md](../FRONTEND/THEME_ADDENDA_REGISTRY_VDS_MAP.md).

| ID | Deliverable | Path / notes | Blocks K-03? |
|----|-------------|--------------|--------------|
| T-01 | Registry motion v2 + visual tokens + validation | `mock_registry_theme_addenda.py`, `build_mock_registry.py` | No |
| T-02 | Severity + chart CSS tokens (obsidian + paper + editor-gray stub) | `vds/themes/semantic-status.css` | No |
| T-03 | `useMotionSignal()` + core technique classes | `vds/motion/`, new hook | No |
| T-04 | Card interaction state mixins on Card / Table | `vds/primitives/primitives.css` | No |
| T-05 | Token audit CI (no rogue hex in face CSS) | `scripts/ci/` | No |

**Wave 1 rule:** org/knowledge panels use `SeverityBadge` + VDS tokens — no per-page hex. Full four-theme liveliness ships with Wave 3 (M023) and P-09 (editor-gray CSS).

---

## P-05 Wave 1 — Organization + Knowledge shell *(implement first)*

| ID | Deliverable | Path / notes | Depends | Mock |
|----|-------------|--------------|---------|------|
| K-01 | Organization portfolio panel | `OrganizationWorkspacePanel.tsx`; wire fleet view BFF | — | M010 |
| K-02 | `/organization/projects` | `app/organization/projects/page.tsx` | K-01 | M014 |
| K-03 | Project overview | `OrganizationProjectOverviewPanel`; `?repo_id=` static-export route | K-02 | M015 |
| K-04 | People & teams | `OrganizationPeoplePanel.tsx`; BFF `/v1/api/organization/*` | K-01 | M011 |
| K-05 | Reports | `OrganizationReportsPanel.tsx`; BFF `/v1/api/reports/*` | K-01 | M013 |
| K-06 | Scan history | `OrganizationProjectScansPanel.tsx`; BFF `/v1/api/workspace/scans/*` | K-03 | M016 |
| K-07 | Knowledge workspace home | `KnowledgeWorkspacePanel.tsx`; BFF `/v1/api/workspace/knowledge` | — | M009 |
| K-08 | Customer segment hook | `useCustomerSegment.ts`; BFF `/v1/api/workspace/segment`; sidebar + org sub-nav filters | K-01, K-07 | — |
| K-09 | Integration smoke | `test_organization_knowledge_smoke.py` | K-01…K-07 | — |

**Wave 1 routing rule:** Replace `PlatformWorkspacePanel` branches for `organization` and `knowledge` with dedicated panels + Next.js sub-routes (static export compatible).

---

## P-05 Wave 2 — Diagram Generator (G-25)

| ID | Deliverable | Notes | Mock |
|----|-------------|-------|------|
| DG-01 | `DiagramGenerator` service | Canonical `DiagramSpec` (kind, nodes, edges, mermaid) | — |
| DG-02 | Phase-1 kinds | architecture, dependency, security from scan data | M004 |
| DG-05 | BFF repository payloads | `/v1/api/workspace/view/repository` per lens | M004 |
| DG-04 | M004 graph lens UI | Lens tabs; replace PanelList placeholder | M004 |
| DG-06 | ImportGraph → Knowledge Objects | Real edges in component topology | — |
| DG-07 | CLI `venruk graph --kind` | json \| mermaid \| png \| svg | — |

**Deferred within P-05 unless pulled forward:** DG-03 (data/event/control flow kinds), DG-08–DG-11 (render pipeline, EKPP templates, M027 embed, export toolbar).

---

## P-05 Wave 3 — Day-One + remaining mocks

| ID | Deliverable | Mock |
|----|-------------|------|
| K-10 | Onboarding wizard overlay | M023 |
| K-11 | `/notifications` page | M025 |
| K-12 | `/copilot` chat panel | M035 |
| K-13 | `/findings/:id` full page (drawer exists) | M019 |
| K-14 | Blueprint viewer + passport share | M027, M028 |
| K-15 | Executive / Trends / Benchmarks face shells | M005–M006, M018, M029 |
| K-16 | Command palette overlay spec | M024 |
| K-17 | Playwright E2E | — |

---

## Explicitly out of scope (P-06+)

| Item | Sprint |
|------|--------|
| Settings admin (integrations, billing, RBAC, audit, SSO) | P-08 |
| Compliance mode UI depth | P-08 |
| Policy editor, suppressions UI | P-06 |
| Platform ops face mode polish | P-06 |
| VDS Editor Gray + Executive Hybrid themes | P-09 |
| Plugin marketplace UI | post-GA |
| Backend hardening (Postgres indexes, billing live) | P-06 |
| SAML | post-GA |

---

## G-25 dependency order (Wave 2)

```
ImportGraph + KnowledgeGraph (scan artifacts)
    └─► DG-01 DiagramGenerator
         ├─► DG-02 diagram kinds
         ├─► DG-06 Knowledge Objects
         ├─► DG-05 BFF → DG-04 M004 lenses
         └─► DG-07 CLI venruk graph --kind
```

---

## Read order for agents

1. This file
2. `P-05/README.md`
3. `FRONTEND/MOCK_REGISTRY.json` entries M009–M011, M013–M016, M004
4. `PlatformWorkspacePanel.tsx` (what to replace)
5. Master plan § P-05 acceptance criteria

---

END
