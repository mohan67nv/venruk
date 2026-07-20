"""Outcome Runtime — event subscription + OutcomeRecord normalization (L1)."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from venruk.product.feature_flags import is_product_enabled
from venruk.product.learning.memory_update import MemoryUpdateService
from venruk.product.learning.models import OutcomeRecord
from venruk.product.learning.store import LearningRepository

_registered: set[str] = set()
_register_lock = threading.Lock()


class OutcomeRuntime:
    """Consumes spine events and normalizes them into OutcomeRecords."""

    CONSUMER_ID = "product.learning.outcome_runtime"

    def __init__(
        self,
        project_root: Path | str,
        *,
        store: LearningRepository | None = None,
        memory: MemoryUpdateService | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store = store or LearningRepository(self._root)
        self._memory = memory or MemoryUpdateService(self._root)
        self._ensure_subscriber()

    def ingest(self, record: OutcomeRecord) -> OutcomeRecord:
        """Ingest one outcome: persist, update memory, emit event."""
        existing = self._store.get(record.outcome_id)
        if existing is not None:
            return existing

        memory_id, fingerprint = self._memory.apply(record)
        memorized = record.with_state(
            "memorized",
            memory_id=memory_id,
            repo_fingerprint=fingerprint,
        )
        self._store.append_outcome(memorized)
        self._store.emit_event(
            "learning.outcome.ingested",
            {
                "outcome_id": memorized.outcome_id,
                "source": memorized.source,
                "repository": memorized.repository,
                "organization": memorized.organization,
            },
        )
        return memorized

    def ingest_from_event(
        self,
        *,
        organization_id: str,
        metadata: dict[str, Any],
    ) -> OutcomeRecord | None:
        try:
            record = OutcomeRecord.from_execution_event(
                organization_id=organization_id,
                metadata=metadata,
            )
        except (KeyError, TypeError, ValueError) as exc:
            self._store.dead_letter(str(exc), metadata)
            return None
        return self.ingest(record)

    def list_outcomes(
        self,
        *,
        organization: str | None = None,
        source: str | None = None,
    ) -> list[OutcomeRecord]:
        return self._store.list_outcomes(organization=organization, source=source)

    @property
    def repository(self) -> LearningRepository:
        return self._store

    def _ensure_subscriber(self) -> None:
        key = str(self._root)
        with _register_lock:
            if key in _registered:
                return
            from venruk.platform.event_bus import get_outcome_event_bus

            runtime = self

            def _handler(event: Any) -> None:
                if not is_product_enabled("product.learning"):
                    return
                if getattr(event, "outcome_type", "") != "execution.outcome.recorded":
                    return
                metadata = dict(getattr(event, "metadata", {}) or {})
                runtime.ingest_from_event(
                    organization_id=str(getattr(event, "organization_id", "default")),
                    metadata=metadata,
                )

            get_outcome_event_bus().subscribe("execution.outcome.recorded", _handler)
            _registered.add(key)


def ensure_outcome_runtime(project_root: Path | str) -> OutcomeRuntime:
    """Idempotent registration for EEP seam and tests."""
    return OutcomeRuntime(project_root)


def reset_outcome_runtime_registry() -> None:
    """Test helper — clear subscriber registration cache."""
    with _register_lock:
        _registered.clear()
