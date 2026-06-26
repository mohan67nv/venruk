"""Feed ConversationSnapshot to Gen3 via public Timeline API."""
from __future__ import annotations

from venruk.copilot.session.snapshot import ConversationSnapshot
from venruk.learning.timeline import EventType, TimelineEvent, TimelineIndex

_INDEX = TimelineIndex()


def ingest_conversation_snapshot(snapshot: ConversationSnapshot) -> TimelineEvent:
    """Append-only Gen3 feed — does not modify Gen1/Gen2/LearningFabric internals."""
    event = TimelineEvent.build(
        snapshot.organization_id,
        EventType.STATUS_CHANGE,
        f"Copilot session {snapshot.session_id} ended",
        metadata={
            "snapshot_id": snapshot.snapshot_id,
            "message_count": str(snapshot.message_count),
            "evidence_grounded_turns": str(snapshot.evidence_grounded_turns),
        },
    )
    _INDEX.add(event)
    return event


def timeline_index() -> TimelineIndex:
    return _INDEX
