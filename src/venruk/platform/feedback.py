"""
Feedback Loop — records engineer decisions as training signal.

Every "mark as FP", "accept risk", "fixed", "suppress" action calls record().
The data accumulates as append-only JSONL. Gen9 learning models train on it.

Extension points:
- record(finding_id, action, actor, reason, recommendation_rank, time_to_action_hours)
- replay(since_iso) → list[FeedbackRecord]   (for model training pipelines)
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

FeedbackAction = Literal["fixed", "suppressed", "accepted_risk", "marked_fp", "deferred"]


@dataclass(frozen=True)
class FeedbackRecord:
    record_id: str
    finding_id: str
    action: FeedbackAction
    actor: str
    reason: str
    recommendation_rank: int
    time_to_action_hours: float
    recorded_at: str
    tenant_id: str = "default"

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "finding_id": self.finding_id,
            "action": self.action,
            "actor": self.actor,
            "reason": self.reason,
            "recommendation_rank": self.recommendation_rank,
            "time_to_action_hours": self.time_to_action_hours,
            "recorded_at": self.recorded_at,
            "tenant_id": self.tenant_id,
        }


class FindingFeedback:
    """
    Feedback loop persisting engineer decisions as structured training data.

    Gen9 upgrade path: after record(), also enqueue to a streaming pipeline
    that updates the recommendation ranking model online. Today: JSONL file only.
    """

    def __init__(self, project_root: Path | str | None = None) -> None:
        if project_root is not None:
            self._path: Path | None = (
                Path(project_root).resolve() / ".venruk" / "store" / "feedback.jsonl"
            )
        else:
            self._path = None
        self._lock = threading.Lock()

    async def record(
        self,
        finding_id: str,
        action: FeedbackAction,
        actor: str,
        reason: str,
        recommendation_rank: int,
        time_to_action_hours: float,
        *,
        tenant_id: str = "default",
    ) -> None:
        """
        Record a finding feedback event.

        Also writes to audit log today; Gen9: also update recommendation
        model training data and trigger online re-ranking.
        """
        import uuid

        record = FeedbackRecord(
            record_id=f"fb-{uuid.uuid4().hex[:12]}",
            finding_id=finding_id,
            action=action,
            actor=actor,
            reason=reason,
            recommendation_rank=recommendation_rank,
            time_to_action_hours=time_to_action_hours,
            recorded_at=datetime.now(UTC).isoformat(),
            tenant_id=tenant_id,
        )
        if self._path is not None:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._lock:
                with open(self._path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(record.to_dict()) + "\n")

    def replay(self, *, since_iso: str | None = None) -> list[FeedbackRecord]:
        """
        Replay all feedback records since a given ISO timestamp.
        Gen9: feed this into the recommendation model training pipeline.
        """
        if self._path is None or not self._path.exists():
            return []
        records: list[FeedbackRecord] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            if since_iso and data.get("recorded_at", "") < since_iso:
                continue
            records.append(
                FeedbackRecord(
                    record_id=str(data.get("record_id", "")),
                    finding_id=str(data.get("finding_id", "")),
                    action=str(data.get("action", "deferred")),  # type: ignore[arg-type]
                    actor=str(data.get("actor", "")),
                    reason=str(data.get("reason", "")),
                    recommendation_rank=int(data.get("recommendation_rank", 0)),
                    time_to_action_hours=float(data.get("time_to_action_hours", 0.0)),
                    recorded_at=str(data.get("recorded_at", "")),
                    tenant_id=str(data.get("tenant_id", "default")),
                )
            )
        return records
