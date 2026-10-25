# Part 08 — Enterprise Platform Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (through **Sprint 7**)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze)

---

## Rollup snapshot (post Sprint 7)

| Metric | Value |
|--------|-------|
| Registry count (Sprint 7 scope) | 6 (ENG-0800, 0801, 0808, 0812, 0814, 0815) |
| ✅ Implemented | **0** |
| 🟡 Partial | **6** (in-scope Sprint 7) |
| ⬜ Missing | **3** (0809, 0813, full 0802–0807 production) |
| **Canonical layer %** | **50%** (6/6 🟡 in Sprint 7 scope) |
| Sprint 7 milestone label | ~75% (coordinator + licensing + portfolio) |
| Tests (Sprint 7 gate) | `test_sprint7_enterprise_platform_green.py` — 9/9 PASS |

**Excluded from Sprint 7:** ENG-0809 Capability Packs (Gen6), ENG-0813 Enterprise Analytics (Gen6).

---

## Sprint changelog (Part 08 only)

| Sprint | Date | Part 08 impact |
|--------|------|----------------|
| **0–6** | 2026-07-05 | Partial trust/compliance/fleet/saas; no coordinator |
| **7** | 2026-07-05 | EnterpriseCoordinator, LicensingPlatform, PortfolioManager, admin RBAC, v1 enterprise API |

---

## Per-capability tracker

| ENG ID | Capability | Status | Primary module(s) | Sprint 7 delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|----------------|-----------|--------------|
| ENG-0800 | Enterprise Coordinator | 🟡 | `enterprise/coordinator.py` | Top-level facade; Platform Core `manage_enterprise()` | All prod enterprise via coordinator | 8 |
| ENG-0801 | Organization Management | 🟡 | `enterprise/organization.py` | VPAS facade over OrganizationIntelligence | Fleet-backed team health | 8 |
| ENG-0808 | Licensing Platform | 🟡 | `enterprise/licensing.py` | Tier seats + TierFeatureGate alignment | Full billing integration | 8 |
| ENG-0812 | Portfolio Management | 🟡 | `enterprise/portfolio.py` | Fleet materialized store views (V-07) | Paginated fleet-scale views | 8 |
| ENG-0814 | Data Residency | 🟡 | `store/residency.py`, `admin.py` | Residency status in health + admin ops | Region-aware store routing | 8 |
| ENG-0815 | Enterprise Administration | 🟡 | `enterprise/admin.py` | RBAC, audit tail, marketplace gates | Full admin console | 8 |

---

## Cross-cutting concerns

| Concern | Status after Sprint 7 | Gap to ✅ | Close sprint |
|---------|----------------------|-----------|--------------|
| G-P1-05 Enterprise Coordinator missing | **Closed** — coordinator live | Production-only dispatch | 8 |
| G-P1-08 Licensing Platform missing | **Closed** — ENG-0808 live | Full SaaS billing wire | 8 |
| G-P1-09 Portfolio Management missing | **Closed** — ENG-0812 live | Fleet-scale pagination | 8 |
| V-07 Enterprise fleet before Portfolio | **Closed** — portfolio on materializer | Sharded recompute at scale | 8 |

---

## Sprint 7 evidence

| Deliverable | Path | Test |
|-------------|------|------|
| EnterpriseCoordinator | `enterprise/coordinator.py` | `test_eng_0800_coordinator_health_and_license` |
| LicensingPlatform | `enterprise/licensing.py` | `test_eng_0808_licensing_aligns_with_tier_gate` |
| PortfolioManager | `enterprise/portfolio.py` | `test_eng_0812_portfolio_on_materialized_store` |
| RBAC enforcement | `enterprise/admin.py` | `test_eng_0800_rbac_denies_unauthorized_admin` |
| Portfolio dispatch | `enterprise/coordinator.py` | `test_eng_0800_portfolio_view_with_org_read` |
| Audit trail | `enterprise/coordinator.py` | `test_eng_0800_audit_trail_on_success` |
| Platform Core seam | `core_coordinator.manage_enterprise()` | `test_platform_core_manage_enterprise_delegates` |
| v1 enterprise routes | `dashboard/v1_routes.py` | `test_v1_enterprise_health_license_portfolio_routes` |
| v1 operations RBAC | `dashboard/v1_routes.py` | `test_v1_enterprise_operations_route_rbac` |

---

## MVP freeze sign-off (pre-Sprint 9)

- [x] In-scope ENG-0800…0808, 0810–0812, 0814–0815 bound + importable (`test_part08_enterprise_mvp_green.py`)
- [x] ENG-0809 Capability Packs / ENG-0813 Enterprise Analytics deferred → **ADR-025** Gen6
- **Sign-off:** `part-08-enterprise-mvp-2026-07-05` — owner: Architecture Board

**Next planned work:** Sprint 9 — Product Capabilities (PC-01…PC-05).
