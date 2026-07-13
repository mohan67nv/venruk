"""P6-7 — SIEM audit export (Splunk HEC + Datadog logs)."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from venruk.trust.audit import AuditEvent


@dataclass(frozen=True)
class SiemForwardResult:
    destination: str
    delivered: int
    failed: int
    dry_run: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "destination": self.destination,
            "delivered": self.delivered,
            "failed": self.failed,
            "dry_run": self.dry_run,
        }


def _audit_payload(event: AuditEvent) -> dict[str, Any]:
    return {
        "event_type": event.event_type,
        "actor": event.actor,
        "resource_type": event.resource_type,
        "resource_id": event.resource_id,
        "tenant_id": event.tenant_id,
        "metadata": event.metadata,
        "timestamp": event.timestamp.isoformat(),
        "source": "venruk-audit",
    }


class SplunkHecExporter:
    """Forward audit events to Splunk HTTP Event Collector."""

    def __init__(self, *, hec_url: str | None = None, token: str | None = None) -> None:
        self._hec_url = hec_url or os.environ.get("VENRUK_SPLUNK_HEC_URL", "")
        self._token = token or os.environ.get("VENRUK_SPLUNK_HEC_TOKEN", "")

    @property
    def configured(self) -> bool:
        return bool(self._hec_url and self._token)

    def send(self, events: list[AuditEvent]) -> SiemForwardResult:
        if not self.configured:
            return SiemForwardResult("splunk", delivered=len(events), failed=0, dry_run=True)

        delivered = 0
        failed = 0
        for event in events:
            body = json.dumps({"event": _audit_payload(event)}).encode()
            request = urllib.request.Request(
                self._hec_url,
                data=body,
                headers={
                    "Authorization": f"Splunk {self._token}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    if 200 <= response.status < 300:
                        delivered += 1
                    else:
                        failed += 1
            except (urllib.error.URLError, TimeoutError):
                failed += 1
        return SiemForwardResult("splunk", delivered=delivered, failed=failed, dry_run=False)


class DatadogLogExporter:
    """Forward audit events to Datadog logs intake."""

    def __init__(self, *, intake_url: str | None = None, api_key: str | None = None) -> None:
        self._intake_url = intake_url or os.environ.get(
            "VENRUK_DATADOG_LOG_INTAKE_URL",
            "https://http-intake.logs.datadoghq.com/api/v2/logs",
        )
        self._api_key = api_key or os.environ.get("DD_API_KEY", "")

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def send(self, events: list[AuditEvent]) -> SiemForwardResult:
        if not self.configured:
            return SiemForwardResult("datadog", delivered=len(events), failed=0, dry_run=True)

        payload = json.dumps([_audit_payload(event) for event in events]).encode()
        request = urllib.request.Request(
            self._intake_url,
            data=payload,
            headers={
                "DD-API-KEY": self._api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                if 200 <= response.status < 300:
                    return SiemForwardResult("datadog", delivered=len(events), failed=0, dry_run=False)
        except (urllib.error.URLError, TimeoutError):
            pass
        return SiemForwardResult("datadog", delivered=0, failed=len(events), dry_run=False)


class SiemExportConnector:
    """Unified SIEM export seam for audit lifecycle events."""

    def __init__(
        self,
        *,
        splunk: SplunkHecExporter | None = None,
        datadog: DatadogLogExporter | None = None,
    ) -> None:
        self._splunk = splunk or SplunkHecExporter()
        self._datadog = datadog or DatadogLogExporter()

    def forward(self, events: list[AuditEvent], *, destination: str = "both") -> dict[str, Any]:
        results: dict[str, Any] = {}
        if destination in {"both", "splunk"}:
            results["splunk"] = self._splunk.send(events).to_dict()
        if destination in {"both", "datadog"}:
            results["datadog"] = self._datadog.send(events).to_dict()
        return results
