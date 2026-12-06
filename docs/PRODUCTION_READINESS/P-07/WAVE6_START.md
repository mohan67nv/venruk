# P-07 Wave 6 — Security gate + ops attestation — START

**Status:** **COMPLETE** — [WAVE6_EXIT.md](./WAVE6_EXIT.md)  
**Started:** 2026-07-21  
**Wave 5 exit:** [WAVE5_EXIT.md](./WAVE5_EXIT.md)

---

## Wave 6 goal

Blocking Bandit/Trivy security CI, cosign verification stub, Multi-AZ guide, RTO/RPO attestation template.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| P7-W6-01 | Blocking security gate script | ✅ |
| P7-W6-02 | Security gate workflow | ✅ |
| P7-W6-03 | Image signature verify stub | ✅ |
| P7-W6-04 | Multi-AZ + RTO/RPO docs | ✅ |
| P7-W6-05 | Security gate tests | ✅ |

---

## Verification

```bash
bash scripts/ci/security-gate.sh
uv run pytest tests/unit/platform/test_security_gate_p07_wave6_green.py -q
```

---

END
