# ADR-011: OSS Integration Hub (Compose, Don't Replace)

**Status:** Accepted  
**Date:** 2026-06-27  
**Deciders:** Platform Qualification Review Board  
**Context:** MRP Wave A — ENT-ST-2, ENT-CR-5, P2-G2-01

---

## Context

Venruk cannot replicate 15 years of SonarQube rules or CodeQL semantic depth in Wave A. Enterprises already run Semgrep, Trivy, and CodeQL in CI. Forking OSS scanners (Option 3) creates maintenance and license risk.

Option 1 (ingest) exists via `venruk ingest` and `ExternalScannerPlugin`. Option 2 (`--with trivy,semgrep`) is the adoption friction remover.

## Decision

1. **Three-layer scan model:** Native baseline → OSS runners/ingest → Intelligence pipeline (unchanged).
2. **Never fork** Trivy/Semgrep/CodeQL engines. Adapters and rule-study only.
3. **Integration Catalog** documents certified tools, formats, and certification status.
4. **Dedup at correlation stage** — same CVE from native + Trivy → one finding.
5. **Sales motion:** "Compose Not Replace" — Venruk adds governance + workspace on top of existing tools.

## Consequences

**Positive:** Faster time-to-competitive parity; respects enterprise toolchain investments.

**Negative:** Venruk must still maintain credible native baseline alone (ADR-010).

## References

- [external-integration-strategy.md](../vision/external-integration-strategy.md)
