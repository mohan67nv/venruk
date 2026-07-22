# P-07 Wave 6 — Security gate + ops attestation — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-21  
**Start:** [WAVE6_START.md](./WAVE6_START.md)  
**Sprint exit:** [SPRINT_EXIT.md](./SPRINT_EXIT.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| P7-W6-01 | `scripts/ci/security-gate.sh` | Bandit HIGH+ blocking |
| P7-W6-02 | `security-gate.yml` workflow | Trivy `exit-code: 1` |
| P7-W6-03 | Cosign verify stub | `scripts/release/verify_image_signature.sh` |
| P7-W6-04 | Multi-AZ + attestation | `MULTI_AZ_DEPLOYMENT.md`, `RTO_RPO_ATTESTATION_TEMPLATE.md` |
| P7-W6-05 | Gate tests | `test_security_gate_p07_wave6_green.py` |

---

END
