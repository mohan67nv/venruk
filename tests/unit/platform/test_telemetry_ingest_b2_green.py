"""P-07 / INTEL-B2-7 — TelemetryIngestPort GA stub."""

from __future__ import annotations

from venruk.platform.telemetry_ingest import (
    OTLP_INGEST_SCHEMA,
    LogRecord,
    MetricRecord,
    NoOpTelemetryIngestPort,
    SpanRecord,
    get_telemetry_ingest_port,
    reset_telemetry_ingest_port,
)


def test_telemetry_ingest_port_is_noop_at_ga() -> None:
    reset_telemetry_ingest_port()
    port = get_telemetry_ingest_port()
    assert isinstance(port, NoOpTelemetryIngestPort)
    port.ingest_traces(
        [
            SpanRecord(
                trace_id="trace-1",
                span_id="span-1",
                name="scan.pipeline",
                service="venruk-worker",
            )
        ]
    )
    port.ingest_metrics(
        [
            MetricRecord(
                name="venruk.scan.pipeline.latency",
                value=42.0,
                unit="ms",
            )
        ]
    )
    port.ingest_logs([LogRecord(body="worker started", severity="INFO")])


def test_telemetry_records_carry_otlp_schema_version() -> None:
    span = SpanRecord(trace_id="t", span_id="s", name="n")
    metric = MetricRecord(name="m", value=1.0)
    log = LogRecord(body="ok")
    assert span.schema_version == OTLP_INGEST_SCHEMA
    assert metric.schema_version == OTLP_INGEST_SCHEMA
    assert log.schema_version == OTLP_INGEST_SCHEMA


def test_telemetry_port_singleton() -> None:
    reset_telemetry_ingest_port()
    first = get_telemetry_ingest_port()
    second = get_telemetry_ingest_port()
    assert first is second
