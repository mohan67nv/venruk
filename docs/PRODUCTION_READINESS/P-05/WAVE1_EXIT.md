# P-05 Wave 1 — Organization + Knowledge shell — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-18  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Sprint:** P-05 (Wave 1 only — Wave 2 G-25 and Wave 3 remain in sprint)

---

## Wave 1 deliverables

| ID | Deliverable | Mock | Status | Evidence |
|----|-------------|------|--------|----------|
| K-01 | Organization portfolio panel | M010 | ✅ | `OrganizationWorkspacePanel.tsx`, fleet BFF |
| K-02 | `/organization/projects` | M014 | ✅ | `app/organization/projects/page.tsx` |
| K-03 | Project overview | M015 | ✅ | `OrganizationProjectOverviewPanel`, `?repo_id=` |
| K-04 | People & teams | M011 | ✅ | `OrganizationPeoplePanel.tsx`, org BFF |
| K-05 | Reports | M013 | ✅ | `OrganizationReportsPanel.tsx`, reports BFF |
| K-06 | Scan history | M016 | ✅ | `OrganizationProjectScansPanel.tsx`, scans BFF |
| K-07 | Knowledge workspace home | M009 | ✅ | `KnowledgeWorkspacePanel.tsx`, knowledge BFF |
| K-08 | Customer segment hook | — | ✅ | `useCustomerSegment.ts`, segment BFF, Option C sidebar |
| K-09 | Integration smoke | — | ✅ | `test_organization_knowledge_smoke.py` |

## Shell UX (post K-08)

- **Option C two-column sidebar** shipped to production (`Sidebar.tsx`)
- Engineering / org modes moved from in-page tabs to sidebar column 2
- Profile, density, org preferences → top-right chip menu (`WorkspaceProfileMenu.tsx`)

## Verification

```bash
make face-build
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
uv run pytest tests/unit/face/test_customer_segment_green.py -q
```

**Run 2026-07-18:** face-build pass; Wave 1 smoke (14 tests) + segment unit tests pass.

## Deferred within P-05

- **Wave 2:** G-25 diagram generator + M004 graph lenses
- **Wave 3:** M023 onboarding, M025 notifications page, M035 copilot, M019 full page, M027/M028 drill-downs, K-17 Playwright E2E

---

END
