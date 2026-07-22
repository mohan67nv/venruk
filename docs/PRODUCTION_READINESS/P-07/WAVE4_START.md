# P-07 Wave 4 — Release pipeline (SBOM + evidence) — START

**Status:** **COMPLETE** — [WAVE4_EXIT.md](./WAVE4_EXIT.md)  
**Started:** 2026-07-21  
**Wave 3 exit:** [WAVE3_EXIT.md](./WAVE3_EXIT.md)

---

## Wave 4 goal

Wire production release workflow with SBOM generation, air-gap bundle verification, and structured release evidence JSON.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| P7-W4-01 | Release SBOM script | ✅ |
| P7-W4-02 | Release evidence recorder | ✅ |
| P7-W4-03 | Production release workflow upgrade | ✅ |
| P7-W4-04 | Release pipeline gate tests | ✅ |

---

## Verification

```bash
bash scripts/release/generate_release_sbom.sh /tmp/sbom.json
uv run pytest tests/unit/platform/test_release_pipeline_p07_wave4_green.py -q
```

---

END
