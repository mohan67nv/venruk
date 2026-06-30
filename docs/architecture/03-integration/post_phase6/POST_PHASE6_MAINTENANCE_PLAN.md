# Post-Phase-6 Maintenance + GTM Scale-Out Plan

**Status:** Active (from P6-18 sign-off)  
**Owner:** Principal Architect + GTM lead  
**Baseline:** Phase 6 frozen at **97.92/100** procurement-complete  
**Target:** Close must-pause exceptions → **98/100** via GTM calendar, not new architecture

---

## Why this track exists

P6-18 closed engineering procurement sign-off. Remaining gaps are **operational and GTM**:

| Gap | Owner | Engineering enabler |
|---|---|---|
| SOC2 Type II certificate | Auditor calendar | Observation tracker + control evidence |
| 3+ F500 references | Sales/GTM | Design partner registry + case study pipeline |
| Production billing live | Platform/SaaS | Stripe adapter readiness + metering |
| Trust center public | Marketing + security | Artifact checklist + diligence pack |

No new Phase 6 features. Maintenance re-verifies frozen seams; GTM scale-out advances pilots and production ops.

---

## Sprint map (MP6-1 … MP6-4)

| Sprint | Focus | Exit |
|---|---|---|
| **MP6-1** | Frozen baseline maintenance gate | P6-17/P6-18 audits PASS; Helm/HPA/CI gates green |
| **MP6-2** | Design partner scale-out | 3 partners registered; ≥1 with live outcome metrics |
| **MP6-3** | GTM production readiness | SOC2 tracker, billing readiness, trust center checklist |
| **MP6-4** | Combined sign-off | Maintenance + GTM gates PASS; must-pause status updated |

---

## MP6-1 — Frozen baseline maintenance

Re-run on every release candidate:

- `phase6_blueprint_audit` — 0 omissions
- `phase6_rc_certification` — PASS
- `procurement_signoff` — PASS at ≥95
- Helm chart v1 + worker HPA manifest present
- `scripts/ci/test-gate-paths.txt` includes MP6 maintenance tests

**Module:** `post_phase6_maintenance.py` → `verify_frozen_baseline()`

---

## MP6-2 — Design partner scale-out

Expand from `design-partner-a` to **3 registered partners**:

| Partner | Industry | Status | Outcome metrics |
|---|---|---|---|
| design-partner-a | Fintech | Active pilot | Live benchmark widget |
| design-partner-b | Healthcare | Active pilot | Metrics seeded |
| design-partner-c | Retail | LOI signed | Onboarding |

**Module:** `gtm_scale_out.py` → `design_partner_registry()`, `verify_design_partner_scale()`

Case study pipeline: [REFERENCE_CASE_STUDY_TEMPLATE.md](../../../enterprise/REFERENCE_CASE_STUDY_TEMPLATE.md)

---

## MP6-3 — GTM production readiness

| Work | Deliverable |
|---|---|
| SOC2 observation | Month tracker through 2027-Q1 target |
| Production billing | Stripe adapter + env contract documented |
| Trust center | Public diligence artifact checklist |

**Module:** `gtm_scale_out.py` → `soc2_observation_tracker()`, `billing_production_readiness()`, `trust_center_checklist()`

---

## MP6-4 — Combined sign-off

Aggregate MP6-1…3 into `POST_PHASE6_GTM_SIGNOFF.md` evidence bundle.

**Exit:** Maintenance gate PASS + GTM scale-out PASS + must-pause exceptions tracked.

---

## CI enforcement

```bash
pytest tests/unit/platform/test_post_phase6_maintenance_mp6_1.py \
  tests/unit/platform/test_gtm_design_partners_mp6_2.py \
  tests/unit/platform/test_gtm_production_readiness_mp6_3.py \
  tests/unit/platform/test_post_phase6_signoff_mp6_4.py -v
```

Paths registered in `scripts/ci/test-gate-paths.txt`.

## Production release maintenance

Every production release runs the MP6 gate **before** the full regression suite:

```bash
# Local (same as production-release.yml)
make post-phase6-maintenance

# Or directly
bash scripts/ci/run-post-phase6-maintenance.sh
```

Workflow: `.github/workflows/production-release.yml`  
Evidence artifact: `post_phase6/evidence/release-maintenance-report.json`

---

## References

- [PHASE6_PROCUREMENT_SIGNOFF.md](../phase6/PHASE6_PROCUREMENT_SIGNOFF.md)
- [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md)
- [PILOT_LAUNCH.md](../../../enterprise/PILOT_LAUNCH.md)
- [SOC2_OBSERVATION_PROGRESS.md](../../../compliance/SOC2_OBSERVATION_PROGRESS.md)
