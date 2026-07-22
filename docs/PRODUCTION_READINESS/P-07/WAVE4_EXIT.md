# P-07 Wave 4 — Release pipeline — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-21  
**Start:** [WAVE4_START.md](./WAVE4_START.md)  
**Wave 5 start:** [WAVE5_START.md](./WAVE5_START.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| P7-W4-01 | CycloneDX SBOM export | `scripts/release/generate_release_sbom.sh` |
| P7-W4-02 | Release evidence JSON | `scripts/release/record_release_evidence.sh` |
| P7-W4-03 | Production release workflow | `.github/workflows/production-release.yml` |
| P7-W4-04 | Gate tests | `test_release_pipeline_p07_wave4_green.py` |

---

END
