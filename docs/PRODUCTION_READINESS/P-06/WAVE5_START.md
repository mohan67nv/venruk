# P-06 Wave 5 — INTEL Bucket 2 schema wiring — START

**Status:** **IN PROGRESS**  
**Started:** 2026-07-21  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Schema spec:** [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md)  
**Wave 4 exit:** [WAVE4_EXIT.md](./WAVE4_EXIT.md)

---

## Wave 5 goal

Ship GA-safe INTEL Bucket 2 schema envelopes on audit, execution, remediation, learning, and knowledge paths. All fields optional — old records must still load.

---

## Deliverables

| ID | Deliverable | Status |
|----|-------------|--------|
| INTEL-B2-1 | Attribution envelope on audit + execution events | ✅ |
| INTEL-B2-2 | Outcome `learning_metadata` extensions | ✅ |
| INTEL-B2-8 | `intent_id` + `external_ref` on knowledge/outcomes | ✅ |

---

## Key paths

| Area | Path |
|------|------|
| Schema helpers | `src/venruk/platform/intel_b2.py` |
| Audit attribution | `src/venruk/trust/audit.py` |
| Execution events | `src/venruk/product/execution/session.py`, `facade.py` |
| Remediation attribution | `src/venruk/fixes/autonomous.py` |
| Learning extensions | `src/venruk/product/learning/models.py`, `store.py` |
| Intent refs | `src/venruk/product/knowledge/models.py`, `knowledge_objects.py` |

---

## Verification

```bash
uv run pytest tests/unit/platform/test_intel_b2_wave5_green.py -q
make lint-gate format-check-gate
```

---

END
