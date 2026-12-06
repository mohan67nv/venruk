"""Venruk Foundation FND1 — OpenTelemetry instrumentation and SLO timers."""
from __future__ import annotations

import functools
import os
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, ParamSpec, TypeVar

try:
    from opentelemetry import metrics, trace
    from opentelemetry.metrics import Histogram

    _OTEL_AVAILABLE = True
except ImportError:  # pragma: no cover - guarded by dependency in pyproject
    metrics = None  # type: ignore[assignment]
    trace = None  # type: ignore[assignment]
    Histogram = Any  # type: ignore[misc, assignment]
    _OTEL_AVAILABLE = False

P = ParamSpec("P")
R = TypeVar("R")

tracer = trace.get_tracer("venruk") if _OTEL_AVAILABLE else None
meter = metrics.get_meter("venruk") if _OTEL_AVAILABLE else None

_LATENCY_BUCKETS = (50, 100, 200, 500, 1000, 2000, 5000, 10_000, 60_000, 600_000)


def _histogram(name: str, *, unit: str = "ms") -> Histogram | None:
    if meter is None:
        return None
    return meter.create_histogram(
        name,
        unit=unit,
        explicit_bucket_boundaries_advisory=list(_LATENCY_BUCKETS),
    )


workspace_latency = _histogram("venruk.api.workspace.view.latency")
scan_latency = _histogram("venruk.scan.pipeline.latency")
pr_delivery_latency = _histogram("venruk.pr.comment.delivery.latency")
diff_latency = _histogram("venruk.workspace.diff.latency")
sarif_export_latency = _histogram("venruk.export.sarif.latency")
fleet_portfolio_latency = _histogram("venruk.fleet.portfolio.latency")
snapshot_read_latency = _histogram("venruk.snapshot.read.latency")
compose_latency = _histogram("venruk.adaptive.compose.latency")
intent_confidence = _histogram("venruk.intent.classification.confidence", unit="1")

if meter is not None:
    error_budget_gauge = meter.create_gauge("venruk.slo.error_budget_remaining", unit="%")
    scan_success_rate = meter.create_gauge("venruk.scan.success_rate")
    findings_count_delta = meter.create_gauge("venruk.findings.count_delta")
    coverage_regression = meter.create_gauge("venruk.scan.coverage_pct")
    false_positive_rate = meter.create_gauge("venruk.findings.fp_rate")
    precision_trend_30d = meter.create_gauge("venruk.findings.precision_30d")
    content_hash_verify = meter.create_gauge("venruk.snapshot.hash_ok")
    deser_error_rate = meter.create_gauge("venruk.snapshot.deser_errors")
    api_error_rate = meter.create_gauge("venruk.api.error_rate")
else:  # pragma: no cover
    error_budget_gauge = None
    scan_success_rate = None
    findings_count_delta = None
    coverage_regression = None
    false_positive_rate = None
    precision_trend_30d = None
    content_hash_verify = None
    deser_error_rate = None
    api_error_rate = None


def record_histogram(histogram: Histogram | None, slo_name: str, elapsed_ms: float, **attrs: str) -> None:
    if histogram is None:
        return
    attributes = {"slo": slo_name, **attrs}
    histogram.record(elapsed_ms, attributes)


@contextmanager
def slo_timer(slo_name: str, histogram: Histogram | None, **attrs: str) -> Iterator[None]:
    start = time.monotonic()
    try:
        yield
    finally:
        record_histogram(histogram, slo_name, (time.monotonic() - start) * 1000, **attrs)


def measure_slo(slo_name: str, histogram: Histogram | None) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Sync decorator — records elapsed ms on the given histogram."""

    def decorator(fn: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            with slo_timer(slo_name, histogram):
                return fn(*args, **kwargs)

        return wrapper

    return decorator


def record_scan_pipeline_duration(elapsed_ms: float, *, lines_scanned: int = 0) -> None:
    tier = "scan_small_repo"
    if lines_scanned >= 100_000:
        tier = "scan_large_repo"
    elif lines_scanned >= 10_000:
        tier = "scan_medium_repo"
    record_histogram(scan_latency, tier, elapsed_ms, tier=tier)


def record_sarif_export_duration(elapsed_ms: float) -> None:
    record_histogram(sarif_export_latency, "sarif_export", elapsed_ms)


def record_workspace_view_duration(elapsed_ms: float, *, cache_hit: bool) -> None:
    slo = "workspace_view_cached" if cache_hit else "workspace_view_cold"
    record_histogram(
        workspace_latency,
        slo,
        elapsed_ms,
        cache="hit" if cache_hit else "miss",
    )


def set_gauge(gauge: Any | None, value: float, **attrs: str) -> None:
    if gauge is None:
        return
    gauge.set(value, attributes=attrs)


def record_snapshot_read_duration(elapsed_ms: float, *, operation: str) -> None:
    record_histogram(snapshot_read_latency, "snapshot_read", elapsed_ms, operation=operation)


def record_snapshot_integrity_result(*, checked: int, passed: int) -> None:
    if checked == 0:
        set_gauge(content_hash_verify, 100.0, status="no_snapshots")
        return
    pct = round(100.0 * passed / checked, 2)
    set_gauge(content_hash_verify, pct, checked=str(checked), passed=str(passed))


def record_scan_quality_gauges(
    *,
    success: bool,
    finding_count: int,
    previous_finding_count: int | None = None,
    files_scanned: int = 0,
    lines_scanned: int = 0,
) -> None:
    set_gauge(scan_success_rate, 1.0 if success else 0.0)
    if previous_finding_count is not None:
        set_gauge(findings_count_delta, float(finding_count - previous_finding_count))
    if lines_scanned > 0:
        coverage = min(100.0, round(100.0 * files_scanned / max(files_scanned, 1), 2))
        set_gauge(coverage_regression, coverage, lines=str(lines_scanned))
    set_gauge(false_positive_rate, 0.0)
    set_gauge(precision_trend_30d, 0.0)


def record_snapshot_deser_error() -> None:
    set_gauge(deser_error_rate, 1.0)


def record_api_response(*, route: str, status_code: int) -> None:
    """Track 5xx as availability signal (FND1 — full SLO burn in FND6)."""
    from venruk.platform.slo_monitor import get_sla_monitor

    get_sla_monitor().record(status_code=status_code)
    if status_code >= 500:
        set_gauge(api_error_rate, 1.0, route=route, status=str(status_code))
    elif status_code < 400:
        set_gauge(api_error_rate, 0.0, route=route, status=str(status_code))


def record_compose_duration(
    elapsed_ms: float,
    *,
    strategy: str,
    intent_kind: str = "unknown",
    confidence: float = 1.0,
) -> None:
    record_histogram(compose_latency, "adaptive_compose", elapsed_ms, strategy=strategy)
    record_histogram(
        intent_confidence,
        "intent_confidence",
        confidence * 100.0,
        intent=intent_kind,
        strategy=strategy,
    )
    from venruk.platform.composition_metrics import record_compose_latency

    record_compose_latency(
        elapsed_ms,
        strategy=strategy,
        intent_kind=intent_kind,
        confidence=confidence,
    )


def otel_enabled_from_env() -> bool:
    return os.environ.get("VENRUK_OTEL_ENABLED", "").lower() in ("1", "true", "yes")


def configure_otel_from_env() -> bool:
    """
    GATE-C1 observability stack entry — enable when ``VENRUK_OTEL_ENABLED=1``.

    Uses OpenTelemetry SDK when installed (``venruk[observability]`` extra);
    otherwise marks API tracers ready for manual export wiring.
    """
    if not otel_enabled_from_env() or not _OTEL_AVAILABLE:
        return False
    try:
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

        resource = Resource.create({"service.name": "venruk"})
        provider = TracerProvider(resource=resource)
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
        trace.set_tracer_provider(provider)
        return True
    except ImportError:
        return True


from venruk.platform.telemetry_ingest import (  # noqa: F401 — INTEL-B2-7 re-export
    LogRecord,
    MetricRecord,
    NoOpTelemetryIngestPort,
    OTLP_INGEST_SCHEMA,
    SpanRecord,
    TelemetryIngestPort,
    get_telemetry_ingest_port,
    reset_telemetry_ingest_port,
)
