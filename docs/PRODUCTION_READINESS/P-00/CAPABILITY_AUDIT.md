# P-00 Capability Audit

**Status:** ACTIVE (Sprint P-00)  
**Owner:** Platform Engineering  
**Last updated:** 2026-07-14  
**Source:** `src/venruk/platform/eng_capability_catalog.py`, `src/venruk/product/registry.py`

Maps every registered capability to **completion sprint**. No new capabilities — depth only.

---

## Summary

| Registry | Implemented | Partial | Missing | GA sprint |
|----------|------------:|--------:|--------:|-----------|
| ENG-* (116) | 12 | 98 | 8 (Gen10) | P-01…P-08 |
| PC-* + DDE | 0 full | All partial | 0 | P-03…P-05, P-08 |

---

## ENG-* — implemented (complete for GA scope)

| ID | Name | Module |
|----|------|--------|
| ENG-0001 | Compute Plane | `venruk.pipeline` |
| ENG-0002 | Persistence Plane | `venruk.store` |
| ENG-0003 | Engineering Workspace | `venruk.workspace` |
| ENG-0401 | Engineering Projection | `venruk.projections.engineering_projection` |
| ENG-0402 | Projection Builder | `venruk.projections.builder` |
| ENG-0403 | Widget Registry | `venruk.projections.widget_catalog` |
| ENG-0408 | MCP Server | `venruk.integrations.mcp_server` |
| ENG-0410 | Web Dashboard | `venruk.dashboard.web` |
| ENG-0411 | CLI Interface | `venruk.cli.app` |
| ENG-0413 | SARIF Renderer | `venruk.reports.sarif` |

*Note: catalog lists 12 implemented; treat remaining implemented entries as presentation/core wiring.*

---

## ENG-* — missing (post-GA only)

| ID | Name | Sprint |
|----|------|--------|
| ENG-0900…0907 | Future Evolution / Gen10 | **After GA** |

---

## ENG-* — partial → target sprint (by layer)

| Layer | Count partial | Primary sprint | Work type |
|-------|-------------:|----------------|-----------|
| Platform Core | 8 | P-06 | Indexes, session, memory continuity (ADR-025 bounds) |
| Platform Intelligence | 14 | P-06 | Query stubs, delivery proxies |
| Engineering Reasoning | 14 | P-06 | Runtime depth, explainability |
| Engineering Experience | 12 | P-02, P-03 | Shell, nav, search, notifications |
| Presentation Platform | 10 | P-01…P-05 | VDS, renderers (Slack/mobile post-GA per ADR-025) |
| Engineering OS | 22 | P-06, P-07 | Workers, queue, gateway, ops |
| Enterprise Platform | 16 | P-08 | RBAC, audit, fleet UI, licensing |
| Future Evolution | 8 missing | Post-GA | Gen10 |

---

## Product capabilities (PC-*)

| ID | Name | Module | Sprint |
|----|------|--------|--------|
| PC-01 | Engineering Identity | `product.identity` | P-03 |
| PC-02 | Voice / DDE | `product.voice`, `product.delight` | P-03, P-09 |
| PC-03 | AI Fix Agent | `product.fix_agent` | P-04 |
| PC-04 | Copilot | `product.copilot` | P-03, P-04 |
| PC-05 | Enterprise | `product.enterprise` | P-08 |
| PC-06 | Execution Program | `product.execution` | P-04 |
| PC-07 | Knowledge Publishing | `product.knowledge` | P-05 |
| PC-08 | Organization Learning | `product.learning` | P-05, P-08 |
| DDE | Developer Delight | `product.delight` | P-09 |

**Gate coverage (P-00):** `tests/unit/product/` added to CI gate — 24 modules.

---

## Build gap → sprint map

| Gap | Sprint |
|-----|--------|
| G-01 CI truth | P-00, P-06 |
| G-02 CLI disclosure | P-00 |
| G-03 Domain policy | P-06 |
| G-04 GitHub App | P-08 |
| G-05 Billing | P-06, P-08 |
| G-06 OIDC prod | P-06, P-08 |
| G-07 Postgres indexes | P-06 |
| G-08 Dashboard | P-02…P-05 |
| G-09 Tech debt | P-00, P-06 |
| G-10 Packaging | P-00 policy, P-10 execution |

---

## ADR-025 deferrals (do not schedule before GA)

- ENG-0004 / ENG-0109 pgvector memory depth
- ENG-0106 real CI telemetry
- ENG-0311, ENG-0404, ENG-0715–0721, ENG-0809, ENG-0813
- ENG-0415–0417 Slack/wallboard/mobile renderers

---

END
