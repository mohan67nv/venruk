# ISO 27001 gap assessment (P6-9 / P6-E4)

**Date:** 2026-07-01  
**Status:** Gap assessment complete — certification TBD  
**SOC 2 overlap:** ~70% (per enterprise roadmap)

## Executive summary

Venruk's existing SOC 2 Type II observation controls cover the majority of ISO/IEC 27001 Annex A requirements relevant to a SaaS security platform. Remaining gaps concentrate on formal ISMS documentation, supplier management, and physical security attestations delegated to cloud providers.

## SOC 2 → ISO 27001 mapping

| SOC 2 (Venruk) | ISO 27001 Annex A | Venruk implementation | Gap |
|---|---|---|---|
| CC6.1 Logical access | A.5.15, A.8.2 | TF-3 RBAC, SSO (MRP-13) | Minor — access review cadence doc |
| CC7.1 Detection | A.8.16 | AuditEmitter, scan.created events | None |
| CC7.2 Monitoring | A.8.16, A.5.24 | Pipeline observability, fleet staleness | Minor — formal IR tabletop schedule |
| CC8.1 Change mgmt | A.8.32 | Policy engine, PR intelligence gate | Minor — change advisory board record |

Additional mappings from [TRUST_FOUNDATION.md](../architecture/01-core/TRUST_FOUNDATION.md) §8.3:

| ISO control | Topic | Venruk status |
|---|---|---|
| A.8.28 | Secure coding | ✅ SAST/rulepack pipeline |
| A.8.9 | Configuration management | ✅ IaC + config scanners |
| A.10.1 | Cryptographic controls | ✅ Ed25519 marketplace signing (P6-7) |
| A.18.1 | Privacy / GDPR | ✅ Bulk erasure (P6-6) |

## Identified gaps (remediation in P6-10+)

1. **A.5.19–A.5.22 Supplier relationships** — document sub-processor review cadence (Splunk, Datadog, cloud region cells).
2. **A.5.29–A.5.30 Business continuity** — formal RTO/RPO targets beyond pilot SLA draft.
3. **A.5.37 Documented operating procedures** — consolidate runbooks referenced in SOC2 observation tracker.
4. **A.7 Physical security** — inherit AWS/GCP SOC reports; add customer-facing statement in Trust Center.

## Recommendation

Proceed with ISO 27001 certification after SOC 2 Type I observation milestone (target 2027-Q1). Re-use SOC 2 evidence bundles under `docs/platform_qualification/PQP-6/evidence/`.

## References

- [SOC2_READINESS.md](./SOC2_READINESS.md)
- [SOC2_OBSERVATION_PROGRESS.md](./SOC2_OBSERVATION_PROGRESS.md)
- [TRUST_CENTER.md](../enterprise/TRUST_CENTER.md)
