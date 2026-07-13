"""P6-7 — SIEM audit export connector."""
from __future__ import annotations

from datetime import UTC, datetime

from venruk.integrations.siem_export import DatadogLogExporter, SiemExportConnector, SplunkHecExporter
from venruk.trust.audit import AuditEvent


def _event() -> AuditEvent:
    return AuditEvent(
        event_type="scan.purged",
        actor="admin",
        resource_type="scan",
        resource_id="scan-1",
        tenant_id="tenant-a",
        timestamp=datetime.now(UTC),
    )


def test_siem_export_dry_run_without_credentials() -> None:
    connector = SiemExportConnector(
        splunk=SplunkHecExporter(hec_url="", token=""),
        datadog=DatadogLogExporter(api_key=""),
    )
    result = connector.forward([_event()], destination="both")
    assert result["splunk"]["dry_run"] is True
    assert result["datadog"]["dry_run"] is True
    assert result["splunk"]["delivered"] == 1


def test_splunk_exporter_reports_not_configured() -> None:
    exporter = SplunkHecExporter(hec_url="", token="")
    assert exporter.configured is False
    payload = exporter.send([_event(), _event()])
    assert payload.delivered == 2
    assert payload.dry_run is True
