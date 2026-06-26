"""ConversationManager — session CRUD."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from venruk.copilot.conversation.lifecycle import ConversationLifecycle
from venruk.copilot.conversation.models import Conversation, ConversationContext, ConversationSession
from venruk.copilot.models import ConversationState


class ConversationManager:
    def __init__(self) -> None:
        self._sessions: dict[str, ConversationSession] = {}
        self._lifecycle = ConversationLifecycle()

    def start_session(
        self,
        organization_id: str = "default",
        tenant_id: str = "default",
        project_root: str = ".",
    ) -> ConversationSession:
        sid = str(uuid.uuid4())
        session = ConversationSession(
            session_id=sid,
            organization_id=organization_id,
            tenant_id=tenant_id,
            context=ConversationContext(
                organization_id=organization_id,
                tenant_id=tenant_id,
                project_root=project_root,
            ),
        )
        self._sessions[sid] = session
        return session

    def get(self, session_id: str) -> ConversationSession | None:
        return self._sessions.get(session_id)

    def require(self, session_id: str) -> ConversationSession:
        session = self.get(session_id)
        if session is None:
            raise KeyError(f"Session not found: {session_id}")
        return session

    def end_session(self, session_id: str) -> ConversationSession:
        session = self.require(session_id)
        self._lifecycle.complete(session)
        return session

    def as_conversation(self, session_id: str) -> Conversation:
        return Conversation(session=self.require(session_id))
