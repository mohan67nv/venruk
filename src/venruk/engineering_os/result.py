"""ENG-0700 / ENG-0712 — Engineering OS result bundles (Sprint 6)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

COMMAND_RESULT_VERSION = "command-result/1.0"
CAPABILITY_RESULT_VERSION = "capability-result/1.0"


@dataclass(frozen=True)
class CommandDispatchResult:
    """Immutable output of CommandBus.dispatch()."""

    command: str
    status: str
    audit_id: str
    result: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    version: str = COMMAND_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "command": self.command,
            "status": self.status,
            "audit_id": self.audit_id,
            "result": self.result,
            "version": self.version,
        }
        if self.error:
            payload["error"] = self.error
        return payload


@dataclass(frozen=True)
class CapabilityInvokeResult:
    """Immutable output of CapabilityRuntime.invoke()."""

    eng_id: str
    status: str
    module: str
    capability_status: str
    result: dict[str, Any] = field(default_factory=dict)
    version: str = CAPABILITY_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "eng_id": self.eng_id,
            "status": self.status,
            "module": self.module,
            "capability_status": self.capability_status,
            "result": self.result,
            "version": self.version,
        }
