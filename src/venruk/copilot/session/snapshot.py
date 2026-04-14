"""ConversationSnapshot for Gen3 (append-only feed)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.copilot.conversation.models import ConversationSession


@dataclass(frozen=True)
class ConversationSnapshot:
    snapshot_id: str
    organization_id: str
    session_id: str
    message_count: int
    evidence_grounded_turns: int
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_session(cls, session: ConversationSession) -> "ConversationSnapshot":
        import uuid

        grounded = sum(
            1 for m in session.history.messages if m.role == "assistant" and m.citations
        )
        return cls(
            snapshot_id=str(uuid.uuid4()),
            organization_id=session.organization_id,
            session_id=session.session_id,
            message_count=len(session.history.messages),
            evidence_grounded_turns=grounded,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "organization_id": self.organization_id,
            "session_id": self.session_id,
            "message_count": self.message_count,
            "evidence_grounded_turns": self.evidence_grounded_turns,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
        }
