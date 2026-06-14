"""
Engineering Memory — Gen5 capability.

When implemented: Venruk remembers every decision on every finding.
Today: stubs that hook into Decision Queue and Recommendation Center.
Gen5: full implementation with pgvector and semantic recall.

Extension points:
- add_memory(finding_id, decision, context, actor) → None
- recall(finding_fingerprint) → MemoryRecord | None
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class MemoryRecord:
    finding_id: str
    decision: str
    context: str
    actor: str
    created_at: str
    metadata: dict[str, Any]


class EngineeringMemoryStore:
    """
    Decision memory store stub.

    Gen5 upgrade path: replace with pgvector-backed store.
    Persistent embedding index keyed on finding fingerprint.
    """

    async def add_memory(
        self,
        finding_id: str,
        decision: str,
        context: str,
        actor: str,
    ) -> None:
        pass  # Gen5: write to pgvector store


class EngineeringMemoryQuery:
    """
    Semantic decision recall stub.

    Gen5 upgrade path: cosine similarity search over all past decisions
    for findings with similar fingerprint, call context, and severity.
    """

    async def recall(self, finding_fingerprint: str) -> MemoryRecord | None:
        return None  # Gen5: semantic search over decision history
