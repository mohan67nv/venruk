# P-07 — OBSERVABILITY + INTEL-B2-7

**Purpose:** Document OTel ingestion interface for post-GA self-healing (C2). GA ships **protocol stub only**.

---

## TelemetryIngestPort (GA stub)

Location: `src/venruk/platform/telemetry_ingest.py` (re-exported from `observability.py`; INTEL-B2-7 stub added P-07 Wave 0)

| Method | Contract |
|--------|----------|
| `ingest_traces(spans: Sequence[SpanRecord])` | OTLP trace batch — no-op at GA |
| `ingest_metrics(metrics: Sequence[MetricRecord])` | OTLP metrics batch — no-op at GA |
| `ingest_logs(logs: Sequence[LogRecord])` | Optional — structured log ship |

**Schema version:** `otlp-ingest/1.0` (reference OTLP 1.x protobuf/JSON mapping in doc comments)

---

## Post-GA C2 flow (planning only)

```
Production telemetry (OTel)
    → TelemetryIngestPort
    → correlate with IntelligenceSnapshot / outcomes (B2-2)
    → diagnose → FixValidationPipeline → canary → outcome record
```

Not implemented at GA.

---

END
