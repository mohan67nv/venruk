"""ConversationSnapshot — feed Gen3 learning from copilot sessions (GA-10D)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.copilot.conversation.models import Conversation


@dataclass(frozen=True)
class ConversationSnapshot:
    """Immutable snapshot of a copilot session for Gen3 outcome tracking."""

    snapshot_id: str
    organization_id: str
    session_id: str
    message_count: int
    evidence_grounded_turns: int
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_conversation(cls, conv: Conversation, organization_id: str = "default") -> "ConversationSnapshot":
        import uuid

        grounded = sum(1 for m in conv.messages if m.role == "assistant" and m.citations)
        return cls(
            snapshot_id=str(uuid.uuid4()),
            organization_id=organization_id,
            session_id=conv.session_id,
            message_count=len(conv.messages),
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
