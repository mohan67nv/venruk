"""P6-4 — Redis/SQS-class queue backend abstraction (ADR-018)."""
from __future__ import annotations

import json
import os
import threading
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class QueueEnvelope:
    """Serialized job payload for worker dequeue."""

    job_id: str
    tenant_id: str
    job_type: str
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "tenant_id": self.tenant_id,
            "job_type": self.job_type,
            "payload": self.payload,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> QueueEnvelope:
        return cls(
            job_id=str(data["job_id"]),
            tenant_id=str(data.get("tenant_id", "default")),
            job_type=str(data["job_type"]),
            payload=dict(data.get("payload", {})),
        )


class QueueBackend(Protocol):
    """Infrastructure adapter for background job delivery."""

    def enqueue(self, envelope: QueueEnvelope) -> None: ...

    def dequeue(self, *, timeout: float = 1.0) -> QueueEnvelope | None: ...

    def ack(self, job_id: str) -> None: ...

    def nack(self, job_id: str, error: str) -> None: ...


class InMemoryQueueBackend:
    """Default backend for solo/dev — thread-safe in-process deque."""

    def __init__(self) -> None:
        self._queue: deque[QueueEnvelope] = deque()
        self._lock = threading.Lock()

    def enqueue(self, envelope: QueueEnvelope) -> None:
        with self._lock:
            self._queue.append(envelope)

    def dequeue(self, *, timeout: float = 1.0) -> QueueEnvelope | None:
        del timeout
        with self._lock:
            if not self._queue:
                return None
            return self._queue.popleft()

    def ack(self, job_id: str) -> None:
        del job_id

    def nack(self, job_id: str, error: str) -> None:
        del job_id, error


class RedisQueueBackend:
    """Redis LPUSH/BRPOP adapter (requires ``redis`` package)."""

    def __init__(self, *, url: str | None = None, queue_name: str = "venruk:jobs") -> None:
        try:
            import redis
        except ImportError as exc:
            raise ImportError(
                "Redis queue backend requires the redis package; "
                "set VENRUK_QUEUE_BACKEND=memory for in-process mode."
            ) from exc

        resolved = url or os.environ.get("VENRUK_REDIS_URL", "redis://localhost:6379/0")
        self._client = redis.Redis.from_url(resolved, decode_responses=True)
        self._queue_name = queue_name

    def enqueue(self, envelope: QueueEnvelope) -> None:
        self._client.lpush(self._queue_name, json.dumps(envelope.to_dict()))

    def dequeue(self, *, timeout: float = 1.0) -> QueueEnvelope | None:
        item = self._client.brpop(self._queue_name, timeout=max(1, int(timeout)))
        if item is None:
            return None
        _, raw = item
        return QueueEnvelope.from_dict(json.loads(raw))

    def ack(self, job_id: str) -> None:
        del job_id

    def nack(self, job_id: str, error: str) -> None:
        del job_id, error


def resolve_queue_backend() -> QueueBackend:
    """Select queue backend from ``VENRUK_QUEUE_BACKEND`` (memory|redis)."""
    backend = os.environ.get("VENRUK_QUEUE_BACKEND", "memory").strip().lower()
    if backend == "redis":
        return RedisQueueBackend()
    return InMemoryQueueBackend()


def resolve_worker_mode() -> str:
    """``inline`` (default), ``async``, or ``consumer``."""
    return os.environ.get("VENRUK_WORKER_MODE", "inline").strip().lower()
