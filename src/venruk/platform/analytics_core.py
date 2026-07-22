"""Gen6 Analytics Core — privacy-respecting event recording + aggregation.

Shared foundation for ENG-0311 Experience Analytics and ENG-0813 Enterprise
Analytics. Records only **aggregate, non-PII** engagement events (event kind,
tenant, optional actor HASH, numeric value) to an append-only JSONL store.

Privacy rules (mirrors DDE §68 / FND3 audit discipline):
  * No raw actor identity is stored — actors are salted-hashed to an opaque id.
  * No free-text payloads; only enum-like ``kind`` + numeric ``value`` + tags.

Gated behind the ``gen6_analytics`` feature flag (default OFF).
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ANALYTICS_EVENT_VERSION = "analytics-event/1.0"
ANALYTICS_REPORT_VERSION = "analytics-report/1.0"

_ACTOR_SALT = "venruk-gen6-analytics"


def _hash_actor(actor: str | None) -> str:
    if not actor:
        return "anonymous"
    digest = hashlib.sha256(f"{_ACTOR_SALT}:{actor}".encode()).hexdigest()
    return f"actor_{digest[:16]}"


@dataclass(frozen=True)
class AnalyticsEvent:
    kind: str                       # e.g. "identity.viewed", "roast.generated"
    tenant_id: str
    actor_hash: str
    value: float = 1.0
    tags: tuple[str, ...] = ()
    recorded_at: str = ""
    version: str = ANALYTICS_EVENT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "tenant_id": self.tenant_id,
            "actor_hash": self.actor_hash,
            "value": self.value,
            "tags": list(self.tags),
            "recorded_at": self.recorded_at,
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AnalyticsEvent:
        return cls(
            kind=str(data.get("kind", "unknown")),
            tenant_id=str(data.get("tenant_id", "default")),
            actor_hash=str(data.get("actor_hash", "anonymous")),
            value=float(data.get("value", 1.0)),
            tags=tuple(data.get("tags", ())),
            recorded_at=str(data.get("recorded_at", "")),
        )


class AnalyticsStore:
    """Append-only JSONL analytics store (privacy-respecting)."""

    def __init__(self, project_root: Path | str, *, domain: str = "analytics") -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / ".venruk" / "store" / f"{domain}_analytics.jsonl"

    def record(
        self,
        kind: str,
        *,
        tenant_id: str = "default",
        actor: str | None = None,
        value: float = 1.0,
        tags: tuple[str, ...] = (),
    ) -> AnalyticsEvent:
        event = AnalyticsEvent(
            kind=kind,
            tenant_id=tenant_id,
            actor_hash=_hash_actor(actor),
            value=value,
            tags=tags,
            recorded_at=datetime.now(UTC).isoformat(),
        )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event.to_dict()) + "\n")
        return event

    def load(self, *, tenant_id: str | None = None) -> list[AnalyticsEvent]:
        if not self._path.exists():
            return []
        events: list[AnalyticsEvent] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                event = AnalyticsEvent.from_dict(json.loads(line))
            except (json.JSONDecodeError, ValueError, TypeError):
                continue
            if tenant_id is None or event.tenant_id == tenant_id:
                events.append(event)
        return events

    def aggregate(self, *, tenant_id: str | None = None) -> dict[str, Any]:
        events = self.load(tenant_id=tenant_id)
        by_kind: dict[str, float] = defaultdict(float)
        unique_actors: set[str] = set()
        for event in events:
            by_kind[event.kind] += event.value
            unique_actors.add(event.actor_hash)
        return {
            "event_count": len(events),
            "unique_actors": len(unique_actors),
            "by_kind": dict(sorted(by_kind.items())),
            "version": ANALYTICS_REPORT_VERSION,
        }
