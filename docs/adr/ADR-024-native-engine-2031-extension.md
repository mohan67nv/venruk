# ADR-024: Native Engine 2031 Extension

**Status:** Accepted  
**Date:** 2026-07-01  
**Deciders:** Native Engine Program (NE-1)  
**Context:** NE-1 blueprint freeze — extend ADR-010 scanner baseline with new rule families and benchmark harness v2  
**Governs:** Sprints NE-1 through NE-8

---

## Context

Phase 6 procurement sign-off (97.92/100) established platform credibility. The native scan engine remains at **5.8/10** on security breadth with a **16-sample** OWASP corpus — insufficient for enterprise launch. NE-1 freezes the [NATIVE_ENGINE_2031_BLUEPRINT.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_2031_BLUEPRINT.md) and ships the first extended rule families.

## Decision

1. **Extend rule namespace** with `CC-HDR`, `CC-PRV` (NE-1); `CC-AUTH`, `CC-API`, `CC-DELTA`, `CC-AI`, `CC-LOGIC`, `CC-INFRA` in subsequent NE sprints.
2. **Benchmark harness v2** — production-parity corpus runner (`corpus_runner.py`), manifest v5 with **40+ samples**, FP panel, **≥90% recall** gate.
3. **Compose-not-replace unchanged** (ADR-011) — no fake multi-language native depth.
4. **Every NE sprint** publishes evidence JSON under `docs/architecture/03-integration/native_engine/evidence/`.
5. **Reject-first audit** vs blueprint before sprint sign-off (`native_engine_blueprint_audit.py`).

## Consequences

**Positive:** Honest enterprise benchmark; header + privacy starters; scaffold for NE-2…NE-8 gates.

**Negative:** NE-1 does not close auth/IDOR/API/AI gaps — those are NE-2…NE-4.

## References

- [NATIVE_ENGINE_SPRINT_PLAN.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_SPRINT_PLAN.md)
- [ADR-010 Scanner Baseline First](ADR-010-scanner-baseline-first.md)
- [ADR-011 OSS Integration Hub](ADR-011-oss-integration-hub.md)
