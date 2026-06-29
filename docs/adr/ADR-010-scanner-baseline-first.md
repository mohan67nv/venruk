# ADR-010: Scanner Baseline First

**Status:** Accepted  
**Date:** 2026-06-27  
**Deciders:** Platform Qualification Review Board  
**Context:** MRP Wave A — ENT-ST-1, P1-G1-01, ENT-CR-3

---

## Context

Enterprise CTO reviews and PQP-1 identified that Venruk cannot win on intelligence-only GTM. Large-repo qualification returned zero findings because fixtures lacked seeded patterns, not because the pipeline failed.

Competitors (Semgrep, CodeQL, SonarQube) own the "scan credibility" budget line. Venruk's moat is governance + workspace + learning — but only after scan inputs are trusted.

## Decision

1. **Native scanner baseline is the day-one product wedge** — benchmark suite, OWASP corpus, taint tracking, and published recall/precision before enterprise GTM claims.
2. **Investment order:** native depth (40%) → OSS composition (25%) → trust/SaaS (25%) → IDE packaging (10%).
3. **No "replaces SonarQube" marketing** until ES8 published benchmarks pass GATE-A1/B1.
4. **Every scanner sprint** must publish benchmark delta in `docs/enterprise/SCANNER_BASELINE_V*.md`.

## Consequences

**Positive:** Measurable progress; PQP-1/PQP-2 re-qualification path clear; developers trust findings.

**Negative:** Delays intelligence-only POC narrative by 4–8 weeks — acceptable.

## References

- [external-integration-strategy.md](../vision/external-integration-strategy.md)
- [PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md](../platform_qualification/PQP-6/PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md)
