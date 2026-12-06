"""INTEL-B2-7 — TelemetryIngestPort OTel-compatible GA stub (P-07).

OTLP 1.x mapping reference only at GA; no production traffic required.
Authority: docs/PRODUCTION_READINESS/INTEL_B2_SCHEMA_SPEC.md § B2-7
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

OTLP_INGEST_SCHEMA = "otlp-ingest/1.0"


@dataclass(frozen=True)
class SpanRecord:
    """OTLP-compatible trace span batch element (stub DTO)."""

    trace_id: str
    span_id: str
    name: str
    service: str = "venruk"
    started_at: str = ""
    ended_at: str = ""
    attributes: dict[str, str] = field(default_factory=dict)
    schema_version: str = OTLP_INGEST_SCHEMA


@dataclass(frozen=True)
class MetricRecord:
    """OTLP-compatible metric batch element (stub DTO)."""

    name: str
    value: float
    unit: str = "1"
    service: str = "venruk"
    recorded_at: str = ""
    attributes: dict[str, str] = field(default_factory=dict)
    schema_version: str = OTLP_INGEST_SCHEMA


@dataclass(frozen=True)
class LogRecord:
    """Structured log batch element (optional OTLP logs mapping)."""

    body: str
    severity: str = "INFO"
    service: str = "venruk"
    recorded_at: str = ""
    attributes: dict[str, str] = field(default_factory=dict)
    schema_version: str = OTLP_INGEST_SCHEMA


class TelemetryIngestPort(Protocol):
    """OTel-compatible telemetry ingest hook — stub at GA (INTEL-B2-7)."""

    def ingest_traces(self, spans: Sequence[SpanRecord]) -> None: ...

    def ingest_metrics(self, metrics: Sequence[MetricRecord]) -> None: ...

    def ingest_logs(self, logs: Sequence[LogRecord]) -> None: ...


class NoOpTelemetryIngestPort:
    """Default GA stub — accepts batches without shipping telemetry."""

    def ingest_traces(self, spans: Sequence[SpanRecord]) -> None:
        _ = spans

    def ingest_metrics(self, metrics: Sequence[MetricRecord]) -> None:
        _ = metrics

    def ingest_logs(self, logs: Sequence[LogRecord]) -> None:
        _ = logs


_default_telemetry_port: TelemetryIngestPort | None = None


def get_telemetry_ingest_port() -> TelemetryIngestPort:
    """Return process-wide telemetry ingest port (no-op at GA)."""
    global _default_telemetry_port
    if _default_telemetry_port is None:
        _default_telemetry_port = NoOpTelemetryIngestPort()
    return _default_telemetry_port


def reset_telemetry_ingest_port() -> None:
    """Test helper — reset singleton ingest port."""
    global _default_telemetry_port
    _default_telemetry_port = None
