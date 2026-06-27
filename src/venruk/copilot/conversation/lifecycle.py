"""Conversation lifecycle management."""
from __future__ import annotations

from datetime import UTC, datetime

from venruk.copilot.conversation.models import ConversationSession
from venruk.copilot.models import ConversationState


class ConversationLifecycle:
    def activate(self, session: ConversationSession) -> None:
        session.state = ConversationState.ACTIVE
        session.updated_at = datetime.now(UTC)

    def pause(self, session: ConversationSession) -> None:
        session.state = ConversationState.PAUSED
        session.updated_at = datetime.now(UTC)

    def complete(self, session: ConversationSession) -> None:
        session.state = ConversationState.COMPLETED
        session.updated_at = datetime.now(UTC)

    def archive(self, session: ConversationSession) -> None:
        session.state = ConversationState.ARCHIVED
        session.updated_at = datetime.now(UTC)
