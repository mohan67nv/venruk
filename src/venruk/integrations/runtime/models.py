"""Provider-neutral runtime domain models (MRP-07 / AR AS7)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class RuntimeSignalKind(str, Enum):
    DEPLOYMENT = "deployment"
    INCIDENT = "incident"
    INVENTORY = "inventory"
    CONTAINER = "container"
    WEBHOOK = "webhook"


@dataclass(frozen=True)
class ServiceIdentity:
    name: str
    namespace: str = ""
    cluster: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"name": self.name, "namespace": self.namespace, "cluster": self.cluster}


@dataclass(frozen=True)
class EnvironmentScope:
    environment: str = "production"
    region: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"environment": self.environment, "region": self.region}


@dataclass(frozen=True)
class DeploymentContext:
    commit_sha: str = ""
    branch: str = ""
    service: ServiceIdentity | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "commit_sha": self.commit_sha,
            "branch": self.branch,
            "service": self.service.to_dict() if self.service else None,
        }


@dataclass(frozen=True)
class RuntimeCorrelationEvidence:
    needles: tuple[str, ...] = ()
    matched_finding_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "needles": list(self.needles),
            "matched_finding_ids": list(self.matched_finding_ids),
        }


@dataclass(frozen=True)
class RuntimeSignal:
    """Normalized runtime event emitted by provider hooks."""

    signal_id: str
    kind: RuntimeSignalKind
    source: str
    title: str = ""
    message: str = ""
    service: ServiceIdentity | None = None
    deployment: DeploymentContext | None = None
    annotations: dict[str, str] = field(default_factory=dict)
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "signal_id": self.signal_id,
            "kind": self.kind.value,
            "source": self.source,
            "title": self.title,
            "message": self.message,
            "service": self.service.to_dict() if self.service else None,
            "deployment": self.deployment.to_dict() if self.deployment else None,
            "annotations": dict(self.annotations),
            "produced_at": self.produced_at.isoformat(),
        }

    def correlation_needles(self) -> tuple[str, ...]:
        parts: list[str] = []
        if self.title:
            parts.append(self.title.lower())
        if self.message:
            parts.append(self.message.lower())
        if self.service and self.service.name:
            parts.append(self.service.name.lower())
        for val in self.annotations.values():
            if val:
                parts.append(str(val).lower())
        return tuple(dict.fromkeys(parts))


@dataclass(frozen=True)
class RuntimeContext:
    """Aggregate runtime state attached to correlation and workspace runtime.v1."""

    tenant_id: str = "default"
    project_root: str = "."
    signals: tuple[RuntimeSignal, ...] = ()
    environment: EnvironmentScope = field(default_factory=EnvironmentScope)

    def to_dict(self) -> dict[str, Any]:
        return {
            "tenant_id": self.tenant_id,
            "project_root": self.project_root,
            "environment": self.environment.to_dict(),
            "signals": [s.to_dict() for s in self.signals],
        }
