# Mock Registry — Official Surface Index (M001–M039)

**Build authority:** [`MOCK_REGISTRY.json`](./MOCK_REGISTRY.json) (generated — schema 2.0.0)  
**Content layer:** [`MOCK_REGISTRY_CLAUDE.json`](./MOCK_REGISTRY_CLAUDE.json)  
**Reference PNGs:** [`mocks/`](./mocks/) (39 official `venruk-dashboard-mock-*.png`)  
**Generator:** `uv run python scripts/engineering/build_mock_registry.py`  
**Build guide:** [`MOCK_REGISTRY.md`](./MOCK_REGISTRY.md)  
**Updated:** 2026-07-21  
**Next sprint owner:** **P-06** (backend hardening)  
**P-05 exit:** [P-05/SPRINT_EXIT.md](../P-05/SPRINT_EXIT.md)

---

## Purpose

Quick **human index** of all 39 dashboard surfaces: mock id, official PNG filename, route, primary data source, and target sprint.

**Single source of truth:** `MOCK_REGISTRY.json` + `mocks/`. Do not maintain parallel image folders or hand-edit the generated JSON.

> **Note:** An informal `docs/UI-design/` exploration folder existed early in the program and was retired. All reference art lives under `mocks/` with names matching registry `file` fields.

---

## Official mock index

| ID | Surface | PNG (`mocks/`) | Route / trigger | Status | Primary `data_sources` |
|----|---------|----------------|-----------------|--------|------------------------|
| **M001** | Home — mission control | `venruk-dashboard-mock-home-mission-control.png` | `/` | ✅ scaffold (P-02/P-03) | `/v1/api/workspace/view/engineering` |
| **M002** | Engineering — Obsidian Glass | `venruk-dashboard-mock-obsidian-glass.png` | `/engineering?mode=engineering` | ✅ scaffold (P-02/P-03) | `/v1/api/workspace/view/engineering` |
| **M003** | Security mode | `venruk-dashboard-mock-security-mode.png` | `/engineering?mode=security` | ✅ scaffold (P-02/P-03) | `/v1/api/workspace/view/security` |
| **M004** | Architecture intelligence (Repository mode) | `venruk-dashboard-mock-architecture-intelligence.png` | `/engineering?mode=repository` | P-05 | `/v1/api/workspace/view/repository` |
| **M005** | Executive summary (dark) | `venruk-dashboard-mock-executive-summary.png` | `/engineering?mode=executive&profile=executive` | P-05 | `/v1/api/workspace/view/executive` |
| **M006** | Executive Paper (full light) | `venruk-dashboard-mock-executive-paper-light.png` | `/engineering?mode=executive&profile=executive` | P-05 | `/v1/api/workspace/view/executive` |
| **M007** | Executive Paper + dark sidebar hybrid | `venruk-dashboard-mock-executive-paper-dark-sidebar.png` | `/engineering?mode=executive` | P-09 | `/v1/api/workspace/view/executive` |
| **M008** | Execution workspace | `venruk-dashboard-mock-execution-workspace.png` | `/execution` | ✅ P-04 | `/v1/api/remediation/queue` |
| **M009** | Knowledge workspace | `venruk-dashboard-mock-knowledge-workspace.png` | `/knowledge` | ✅ P-05 K-07 | `/v1/api/workspace/knowledge` |
| **M010** | Organization — portfolio | `venruk-dashboard-mock-portfolio-organization.png` | `/organization` | ✅ P-05 K-01 | `/v1/api/workspace/view/fleet` |
| **M011** | People & teams | `venruk-dashboard-mock-people-teams.png` | `/organization/people` | ✅ P-05 K-04 | `/v1/api/organization/teams` |
| **M012** | Platform operations | `venruk-dashboard-mock-platform-operations.png` | `/engineering?mode=platform` | P-06 | `/v1/api/workspace/view/platform` |
| **M013** | Reports | `venruk-dashboard-mock-reports.png` | `/organization/reports` | ✅ P-05 K-05 | `/v1/api/reports/export` |
| **M014** | Organization projects | `venruk-dashboard-mock-organization-projects.png` | `/organization/projects` | ✅ P-05 K-02 | `/api/workspace/repos` |
| **M015** | Project overview | `venruk-dashboard-mock-project-overview.png` | `/organization/projects/:slug` | ✅ P-05 K-03 | `/v1/api/workspace/view/engineering` |
| **M016** | Scan history | `venruk-dashboard-mock-scan-history.png` | `/organization/projects/:slug/scans` | ✅ P-05 K-06 | `/v1/api/workspace/scans` |
| **M017** | Compliance mode | `venruk-dashboard-mock-compliance-mode.png` | `/engineering?mode=compliance` | P-08 | `/v1/api/workspace/view/compliance` |
| **M018** | Trends mode | `venruk-dashboard-mock-trends-mode.png` | `/engineering?mode=trends` | P-05 | `/v1/api/workspace/view/trends` |
| **M019** | Copilot finding detail | `venruk-dashboard-mock-copilot-finding-detail.png` | `/findings/detail?id=` (static export; registry `/findings/:id`) | partial → P-05 K-13 | `/v1/api/workspace/findings/{id}` |
| **M020** | Workflow mode | `venruk-dashboard-mock-workflow-mode.png` | `/engineering?mode=workflow` | partial → P-05 | `/v1/api/workspace/view/workflow` |
| **M021** | Integration hub | `venruk-dashboard-mock-integration-hub-editor-gray.png` | `/settings/integrations` | P-08 | `/v1/api/integrations/catalog` |
| **M022** | Policy rules editor | `venruk-dashboard-mock-policy-rules-editor-editor-gray.png` | `/settings/policies` | P-06 | `/v1/api/governance/policies` |
| **M023** | Day One onboarding wizard | `venruk-dashboard-mock-onboarding-wizard.png` | `/onboarding` | P-05 | `/api/v1/auth/sso/authorize` |
| **M024** | Command palette | `venruk-dashboard-mock-command-palette.png` | overlay — Cmd+K / header search | P-05 | `client_route_index` |
| **M025** | Notifications center | `venruk-dashboard-mock-notifications-center.png` | `/notifications` | P-05 | `/api/workspace/notifications` |
| **M026** | PR Review surface | `venruk-dashboard-mock-pr-review-surface.png` | `/engineering/reviews` | P-05 | `/v1/api/product/copilot/chat` |
| **M027** | Blueprint viewer | `venruk-dashboard-mock-blueprint-viewer.png` | `/knowledge/blueprint/detail?id=` | P-05 | `/v1/api/product/knowledge/blueprints/{id}` |
| **M028** | Passport viewer | `venruk-dashboard-mock-passport-viewer.png` | `/knowledge/passport` | P-05 | `/v1/api/product/knowledge/passport` |
| **M029** | Benchmarks mode | `venruk-dashboard-mock-benchmarks-mode.png` | `/engineering?mode=benchmarks` | P-05 | `/v1/api/workspace/view/benchmarks` |
| **M030** | Billing & licensing admin | `venruk-dashboard-mock-billing-admin.png` | `/settings/billing` | P-08 | `/v1/api/enterprise/licensing` |
| **M031** | RBAC roles editor | `venruk-dashboard-mock-rbac-roles-editor.png` | `/settings/roles` | P-08 | `/v1/api/trust/scopes` |
| **M032** | Audit center | `venruk-dashboard-mock-audit-center.png` | `/settings/audit` | P-08 | `/v1/api/trust/audit` |
| **M033** | SSO / auth admin | `venruk-dashboard-mock-sso-auth-admin.png` | `/settings/security` | P-08 | `/api/v1/auth/sso/authorize` |
| **M034** | Webhooks & alerting | `venruk-dashboard-mock-webhooks-alerting.png` | `/settings/webhooks` | P-08 | `/v1/api/integrations/webhooks` |
| **M035** | Venruk AI chat (registry path `/copilot`) | `venruk-dashboard-mock-copilot-chat.png` | `/venruk-ai` · alias `/copilot` | P-05 K-12 | `/v1/api/product/copilot/chat` |
| **M036** | Suppression rule manager | `venruk-dashboard-mock-suppression-manager.png` | `/settings/suppressions` | P-06 | `/v1/api/governance/suppressions` |
| **M037** | API keys portal | `venruk-dashboard-mock-api-keys-portal.png` | `/settings/api-keys` | P-08 | `/v1/api/trust/api-keys` |
| **M038** | Plugin marketplace | `venruk-dashboard-mock-plugin-marketplace.png` | `/settings/marketplace` | post-GA | `/v1/api/ecosystem/marketplace` |
| **M039** | Mobile / tablet responsive spec | `venruk-dashboard-mock-mobile-tablet-responsive.png` | responsive (all routes) | P-09 | — |

*Status column is a planning snapshot; see [01_LIVE_EXECUTION_STATUS.md](../01_LIVE_EXECUTION_STATUS.md) for shipped evidence. Full endpoint lists are in `MOCK_REGISTRY.json` → `mocks[].data_sources`.*

---

## Sprint grouping (planning)

| Sprint | Mocks |
|--------|-------|
| **Shipped / partial** | M001–M003, M008, M016 route, M019 drawer, M020 shell |
| **P-05** | M004–M006, M009–M011, M013–M015, M018–M019 page, M023–M029, M035 |
| **P-06** | M012, M022, M036 |
| **P-08** | M017, M021, M030–M034, M037 |
| **P-09** | M007, M039 + four-theme fidelity / visual regression |
| **post-GA** | M038 |

---

## P-05 priorities (from registry)

1. Knowledge workspace + drill-downs (M009, M027, M028)
2. Organization sub-routes (M010–M016)
3. Repository / executive / trends / benchmarks face modes (M004–M006, M018, M029) + **G-25** diagram lenses on M004
4. Onboarding overlay M023, notifications M025, copilot M035, command palette M024
5. Full `/findings/:id` page (M019) — drawer shipped in P-03/P-04

---

## Regenerate after registry edits

```bash
uv run python scripts/engineering/build_mock_registry.py
```

Edit `scripts/engineering/build_mock_registry.py` (`MOCK_DEFS`, `FOLD_MAP`) or `MOCK_REGISTRY_CLAUDE.json` — then regenerate. Update this index when sprint ownership or routes change materially.

---

## Field checklist (external registry compare)

When diffing another registry JSON against ours, compare per mock:

- `id`, `route`, `query`, `layout_template`
- `components[]`, `data_sources[]`, `hero`
- `theme_reference`, `themes_compatible`
- `segment_visibility`, `tier_gate`
- `motion[]`, `fidelity_notes`, `sprint`, `acceptance`

Global sections: `global.shell`, `global.themes`, `global.motion_catalog`, `implementation_gaps`.

---

END
