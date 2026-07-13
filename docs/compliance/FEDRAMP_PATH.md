# FedRAMP authorization path (P6-12 / P6-E4)

**Date:** 2026-07-01  
**Status:** Path document only — **no FedRAMP authorization claim**  
**Owner:** Compliance + GTM

## Executive stance

Venruk does **not** hold FedRAMP authorization today and will not claim FedRAMP readiness until a US federal sponsor pipeline exists. Until then, regulated customers should deploy via **private cloud**, **dedicated SaaS cells** (US residency per P6-6), or **on-prem / air-gapped** profiles (see [air-gapped.md](../enterprise/air-gapped.md)).

This aligns with [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../architecture/00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md) §5.

## Why FedRAMP is deferred

| Requirement | Venruk today | Gap |
|---|---|---|
| US data residency | EU/US cells (P6-6) | FedRAMP requires US-only boundary for federal workloads |
| 3PAO assessment | Pen test cycle 2 complete (P6-11) | FedRAMP 3PAO scope + continuous monitoring program |
| Sponsor agency | None engaged | Required for FedRAMP Moderate/High |
| Program cost / timeline | Not budgeted | Typical 12–24+ months, $500k–2M+ |

## Recommended customer path (2026–2028)

1. **Enterprise on-prem** — air-gapped + Ollama copilot; verify with `verify_onprem_parity()`.
2. **Dedicated US SaaS cell** — tenant isolation + residency controls from P6-6.
3. **SOC 2 Type II + ISO 27001** — pursue before FedRAMP to reuse ~70% control evidence.

## FedRAMP readiness checklist (future)

When a federal sponsor emerges:

- [ ] Appoint FedRAMP PMO and 3PAO engagement
- [ ] Freeze US-only deployment boundary (no cross-border replication)
- [ ] Map NIST 800-53 controls to Venruk trust foundation + runbooks
- [ ] Implement continuous monitoring (ConMon) telemetry export
- [ ] Complete SSP, POA&M, and SAR packages

## What we will **not** do before sponsorship

- Market "FedRAMP ready" or "FedRAMP in progress" without 3PAO + agency letter
- Route federal data through EU cells
- Substitute SOC 2 Type II for FedRAMP authorization

## References

- [ISO27001_GAP_ASSESSMENT.md](./ISO27001_GAP_ASSESSMENT.md)
- [SOC2_OBSERVATION_PROGRESS.md](./SOC2_OBSERVATION_PROGRESS.md)
- [P6-12 evidence](../architecture/03-integration/phase6/P6-12_EVIDENCE.md)
