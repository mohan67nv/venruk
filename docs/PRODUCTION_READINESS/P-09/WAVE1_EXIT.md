# P-09 Wave 1 — Day-One journey — EXIT

**Status:** **COMPLETE**  
**Closed:** 2026-07-22  
**Start:** [WAVE1_START.md](./WAVE1_START.md)  
**Wave 2 start:** [WAVE2_START.md](./WAVE2_START.md)

---

## Exit checklist

| ID | Deliverable | Evidence |
|----|-------------|----------|
| P9-W1-01 | Day-One step manifest + success criteria | `product/launch/day_one_journey.py` |
| P9-W1-02 | Evidence verification helper | `verify_day_one_evidence()` |
| P9-W1-03 | `/v1/api/launch/day-one` BFF | `dashboard/routes/launch_routes.py` |

---

## Verification (green at exit)

```bash
uv run pytest tests/unit/product/test_day_one_journey_p09_wave1_green.py -q
make lint-gate format-check-gate
```

---

END
