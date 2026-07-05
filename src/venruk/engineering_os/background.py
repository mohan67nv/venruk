"""ENG-0718 — Background Services Manager."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ServiceHealth:
    service_id: str
    status: str = "stopped"

    def to_dict(self) -> dict[str, Any]:
        return {"service_id": self.service_id, "status": self.status}


class BackgroundServiceManager:
    """ENG-0718 — long-running platform services."""

    ENG_ID = "ENG-0718"

    def __init__(self) -> None:
        self._services: dict[str, ServiceHealth] = {}

    def start_service(self, service_id: str) -> None:
        self._services[service_id] = ServiceHealth(service_id=service_id, status="running")

    def stop_service(self, service_id: str) -> None:
        if service_id in self._services:
            self._services[service_id].status = "stopped"

    def health(self) -> dict[str, ServiceHealth]:
        return dict(self._services)
