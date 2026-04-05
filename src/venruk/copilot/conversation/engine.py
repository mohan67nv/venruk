"""ConversationEngine — session-aware copilot (GA-10B)."""
from __future__ import annotations

import uuid
from typing import Any

from venruk.copilot.conversation.models import Conversation, Message
from venruk.copilot.evidence.resolver import EvidenceResolver
from venruk.copilot.kernel import CopilotKernel, CopilotResponse
from venruk.copilot.session.snapshot import ConversationSnapshot
from venruk.trust.ai_decision import AIDecisionRecord, record_ai_decision


class ConversationEngine:
    """Manages multi-turn copilot sessions with evidence and audit."""

    def __init__(self, kernel: CopilotKernel) -> None:
        self._kernel = kernel
        self._resolver = EvidenceResolver()
        self._sessions: dict[str, Conversation] = {}

    def start_session(self) -> str:
        sid = str(uuid.uuid4())
        self._sessions[sid] = Conversation(session_id=sid)
        return sid

    def ask(
        self,
        session_id: str,
        query: str,
        platform_result: Any | None,
        *,
        actor: str = "user",
    ) -> CopilotResponse:
        conv = self._sessions.setdefault(session_id, Conversation(session_id=session_id))
        conv.messages.append(Message(role="user", content=query))

        response = self._kernel.ask(query, platform_result)
        conv.messages.append(
            Message(role="assistant", content=response.answer, citations=response.citations)
        )

        record_ai_decision(
            AIDecisionRecord(
                actor=actor,
                model_provider=self._kernel.config.model_provider,
                query=query,
                has_evidence=response.has_evidence,
                citation_count=len(response.citations),
            )
        )
        return response

    def snapshot(self, session_id: str, organization_id: str = "default") -> ConversationSnapshot:
        conv = self._sessions[session_id]
        return ConversationSnapshot.from_conversation(conv, organization_id=organization_id)
