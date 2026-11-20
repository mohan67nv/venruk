# Sprint P-07 — Cloud Platform — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-21  
**Master plan:** [§ P-07](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-07--cloud-platform)  
**P-06 exit:** [P-06/WAVE5_EXIT.md](../P-06/WAVE5_EXIT.md)  
**Wave exits:** [WAVE0_EXIT](./WAVE0_EXIT.md) · [WAVE1_EXIT](./WAVE1_EXIT.md) · [WAVE2_EXIT](./WAVE2_EXIT.md) · [WAVE3_EXIT](./WAVE3_EXIT.md) · [WAVE4_EXIT](./WAVE4_EXIT.md) · [WAVE5_EXIT](./WAVE5_EXIT.md) · [WAVE6_EXIT](./WAVE6_EXIT.md)

---

## Sprint goal

Make Venruk **deployable, observable, and recoverable** on Kubernetes with production operations.

**North-star delivered:** Helm profiles, SRE observability pack, backup/restore proof, air-gap bundle, release SBOM pipeline, secrets path, blocking security CI.

---

## Wave summary

| Wave | Focus | Exit | Status |
|------|-------|------|--------|
| 0 | Telemetry ingest stub (INTEL-B2-7) | [WAVE0_EXIT](./WAVE0_EXIT.md) | ✅ |
| 1 | Helm profiles + staging deploy | [WAVE1_EXIT](./WAVE1_EXIT.md) | ✅ |
| 2 | Observability pack | [WAVE2_EXIT](./WAVE2_EXIT.md) | ✅ |
| 3 | Backup drill + air-gap bundle | [WAVE3_EXIT](./WAVE3_EXIT.md) | ✅ |
| 4 | Release SBOM + evidence | [WAVE4_EXIT](./WAVE4_EXIT.md) | ✅ |
| 5 | Secrets + Vault stub | [WAVE5_EXIT](./WAVE5_EXIT.md) | ✅ |
| 6 | Security gate + Multi-AZ attestation | [WAVE6_EXIT](./WAVE6_EXIT.md) | ✅ |

---

## Master plan acceptance (honest)

| Criterion | Result | Evidence |
|-----------|--------|----------|
| Helm dev/staging/production profiles | ✅ | `values-*.yaml`, staging CI |
| Observability dashboards + alerts | ✅ | `deploy/observability/` |
| Backup + restore drill | ✅ | `run_restore_drill.sh`, Helm CronJob |
| Air-gap bundle | ✅ | `build_airgap_bundle.sh` |
| Production release + SBOM | ✅ | `production-release.yml` |
| Secrets K8s path + rotation doc | ✅ | Helm secretRef, rotation runbook |
| Blocking security CI (Critical/High) | ✅ | `security-gate.yml` |
| Multi-AZ guide + RTO/RPO template | ✅ | Ops docs |
| Full cosign wiring in CI | ◻ Partial | Verify stub only — post-GA |
| Staging auto-deploy to cluster | ◻ Partial | Helm validate CI only |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_helm_profiles_p07_green.py \
  tests/unit/platform/test_observability_pack_p07_wave2_green.py \
  tests/unit/platform/test_backup_airgap_p07_wave3_green.py \
  tests/unit/platform/test_release_pipeline_p07_wave4_green.py \
  tests/unit/platform/test_secrets_helm_p07_wave5_green.py \
  tests/unit/platform/test_security_gate_p07_wave6_green.py -q
bash scripts/ci/security-gate.sh
make lint-gate format-check-gate
```

---

## Deferred to P-08+

- Vault Agent sidecar automation
- Cosign sign + verify in release pipeline (stub shipped)
- Live staging cluster auto-deploy (GitOps)
- OTel ingest runtime (B2-7 stub only)

---

END
