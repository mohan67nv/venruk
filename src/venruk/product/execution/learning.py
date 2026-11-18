"""Execution Learning Runtime (E8) — outcome → memory + Gen3 learning.

REUSES (program section 10.7):
  * Gen3 ``learning.fabric.LearningFabric`` / ``OutcomeEngine``
  * ``intelligence.memory_store.EngineeringMemoryStore`` (ENG-0004)
  * ``platform.engineering_memory_bridge`` workspace continuity pattern

Persists outcomes to ``.venruk/store/execution_outcomes.jsonl`` (additive).
Registers the Program 14 stub consumer on ``execution.outcome.recorded``.
"""
from __future__ import annotations

import json
import threading
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.learning.engines import OutcomeType
from venruk.learning.fabric import LearningFabric
from venruk.product.execution.models import EngineeringOutcome, EngineeringSession

OUTCOMES_FILENAME = "execution_outcomes.jsonl"
OLP_INBOX_FILENAME = "olp_outcome_inbox.jsonl"

_EEP_TO_OUTCOME_TYPE: dict[str, OutcomeType] = {
    "merged": OutcomeType.ADOPTED,
    "rejected": OutcomeType.REJECTED,
    "regression": OutcomeType.PARTIAL,
    "rollback": OutcomeType.REJECTED,
    "improvement": OutcomeType.ADOPTED,
    "deferred": OutcomeType.IGNORED,
}

_EEP_TO_MEMORY_DECISION: dict[str, str] = {
    "merged": "fixed",
    "rejected": "suppressed",
    "regression": "deferred",
    "rollback": "deferred",
    "improvement": "fixed",
    "deferred": "deferred",
}

_stub_registered: set[str] = set()
_stub_lock = threading.Lock()
_consumer_registered: set[str] = set()
_consumer_lock = threading.Lock()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


class ExecutionLearningRuntime:
    """Wire Engineering Outcomes into Gen3 learning and Engineering Memory."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        fabric: LearningFabric | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store_dir = self._root / ".venruk" / "store"
        self._outcomes_path = self._store_dir / OUTCOMES_FILENAME
        self._olp_inbox_path = self._store_dir / OLP_INBOX_FILENAME
        self._fabric = fabric or LearningFabric()
        self._lock = threading.Lock()
        self._ensure_program14_stub()

    def record(
        self,
        outcome: EngineeringOutcome,
        session: EngineeringSession,
        *,
        organization: str = "default",
        workspace_snapshot_id: str = "",
        actor: str = "system",
    ) -> EngineeringOutcome:
        """Record one Engineering Outcome across memory + Gen3 + JSONL store."""
        outcome_type = _EEP_TO_OUTCOME_TYPE.get(
            outcome.final_outcome, OutcomeType.UNKNOWN
        )
        evidence = (
            f"session={outcome.session_id};patch={outcome.patch_id};"
            f"predicted={outcome.confidence_predicted};actual={outcome.confidence_actual}"
        )

        rec = self._fabric.record_outcome(
            organization,
            outcome.session_id,
            f"EEP session {outcome.session_id}",
            outcome_type.value,
            evidence=evidence,
        )

        memory_id = self._write_engineering_memory(
            outcome,
            organization=organization,
            actor=actor,
        )

        record = {
            **outcome.to_dict(),
            "organization": organization,
            "workspace_snapshot_id": workspace_snapshot_id or session.workspace_snapshot_id,
            "learning_outcome_id": rec.identity,
            "memory_id": memory_id,
            "gen3_outcome_type": outcome_type.value,
            "recorded_at": _now_iso(),
        }
        with self._lock:
            self._store_dir.mkdir(parents=True, exist_ok=True)
            with self._outcomes_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")

        learning_metadata = {
            "learning_outcome_id": rec.identity,
            "memory_id": memory_id,
            "gen3_outcome_type": outcome_type.value,
            "confidence_accuracy": round(
                1.0 - abs(outcome.confidence_predicted - outcome.confidence_actual), 4
            ),
        }
        from venruk.platform.intel_b2 import merge_learning_metadata_extensions

        learning_metadata = merge_learning_metadata_extensions(
            learning_metadata,
            feedback_channel="execution",
        )
        return replace(outcome, learning_metadata=learning_metadata)

    def list_outcomes(self, *, organization: str | None = None) -> list[dict[str, Any]]:
        """Org-scoped outcome history for GET /execution/outcomes."""
        if not self._outcomes_path.exists():
            return []
        rows: list[dict[str, Any]] = []
        with self._outcomes_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if organization is None or row.get("organization") == organization:
                    rows.append(row)
        return rows

    def _write_engineering_memory(
        self,
        outcome: EngineeringOutcome,
        *,
        organization: str,
        actor: str,
    ) -> str:
        """Sync write to engineering_memory.jsonl (avoids asyncio in FastAPI routes)."""
        import uuid

        from venruk.intelligence.memory_store import MemoryRecord

        decision = _EEP_TO_MEMORY_DECISION.get(outcome.final_outcome, "deferred")
        fingerprint = outcome.patch_id or outcome.session_id
        record = MemoryRecord(
            memory_id=f"mem-{uuid.uuid4().hex[:12]}",
            finding_fingerprint=fingerprint,
            finding_category="execution",
            decision=decision,  # type: ignore[arg-type]
            decision_reason=f"EEP outcome: {outcome.final_outcome}",
            actor=actor,
            time_to_decision_hours=0.0,
            recommendation_rank=1,
            tenant_id=organization,
            created_at=_now_iso(),
            rule_family="product.execution",
        )
        mem_path = self._store_dir / "engineering_memory.jsonl"
        mem_path.parent.mkdir(parents=True, exist_ok=True)
        with mem_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record.to_dict()) + "\n")
        return record.memory_id

    def _ensure_program14_stub(self) -> None:
        """Register OLP consumer once per project root (Program 14 seam)."""
        register_olp_consumer(self._root)


def register_olp_consumer(project_root: Path | str) -> Path:
    """Idempotent OLP consumer — OutcomeRuntime when learning ON, legacy stub otherwise."""
    from venruk.product.learning.outcome_consumer import inbox_path

    root = Path(project_root).resolve()
    key = str(root)
    with _consumer_lock:
        if key in _consumer_registered:
            return inbox_path(root)
        from venruk.product.feature_flags import is_product_enabled

        if is_product_enabled("product.learning"):
            from venruk.product.learning import ensure_outcome_runtime

            ensure_outcome_runtime(root)
        else:
            _register_legacy_olp_stub(root)
        _consumer_registered.add(key)
    return inbox_path(root)


def _register_legacy_olp_stub(project_root: Path | str) -> None:
    """Legacy inbox stub when product.learning is disabled."""
    key = str(Path(project_root).resolve())
    with _stub_lock:
        if key in _stub_registered:
            return
        from venruk.platform.event_bus import get_outcome_event_bus

        root = Path(project_root).resolve()
        inbox = root / ".venruk" / "store" / OLP_INBOX_FILENAME

        def _handler(event: Any) -> None:
            if event.outcome_type != "execution.outcome.recorded":
                return
            payload = {
                "consumed_by": "product.learning.outcome_consumer_stub",
                "outcome_type": event.outcome_type,
                "organization_id": event.organization_id,
                "recommendation_id": event.recommendation_id,
                "metadata": event.metadata,
                "consumed_at": _now_iso(),
            }
            inbox.parent.mkdir(parents=True, exist_ok=True)
            with inbox.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(payload, default=str) + "\n")

        get_outcome_event_bus().subscribe("execution.outcome.recorded", _handler)
        _stub_registered.add(key)


def reset_learning_stub_registry() -> None:
    """Test helper — clear Program 14 consumer registration cache."""
    with _stub_lock:
        _stub_registered.clear()
    with _consumer_lock:
        _consumer_registered.clear()
