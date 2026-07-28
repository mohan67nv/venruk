"""ENG-0701 — Platform Runtime — health and startup orchestration (Sprint 6)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.platform.health import liveness_payload, readiness_payload


class PlatformRuntime:
    """Health, startup, and graceful readiness checks for the OS layer."""

    ENG_ID = "ENG-0701"

    def __init__(self, *, project_root: Path | str | None = None, service: str = "venruk-os") -> None:
        self._root = Path(project_root or ".").resolve()
        self._service = service
        self._started = False

    def startup(self) -> dict[str, Any]:
        self._started = True
        live = self.liveness()
        _code, readiness = readiness_payload(project_root=self._root, service=self._service)
        return {
            "started": True,
            "liveness": live,
            "readiness": readiness,
            "ready": readiness.get("status") == "ok",
            "schema": "platform_runtime/1.0",
        }

    def liveness(self) -> dict[str, str]:
        return liveness_payload(service=self._service)

    def readiness(self) -> tuple[int, dict[str, Any]]:
        return readiness_payload(project_root=self._root, service=self._service)

    @property
    def is_started(self) -> bool:
        return self._started
