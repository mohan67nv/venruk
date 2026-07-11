"""Lesson publishing — WisdomEntry → P13 Knowledge Objects (L6)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from venruk.product.feature_flags import is_product_enabled

if TYPE_CHECKING:
    from venruk.product.knowledge.models import KnowledgeObject
    from venruk.product.learning.models import WisdomEntry

LESSON_SNAPSHOT_ID = "olp-lesson/1.0"


def lesson_object_id(lesson_id: str) -> str:
    return f"kobj.lesson.{lesson_id}"


def wisdom_to_knowledge_object(
    entry: WisdomEntry,
    *,
    snapshot_id: str = LESSON_SNAPSHOT_ID,
) -> KnowledgeObject:
    from venruk.product.knowledge.models import KnowledgeObject

    return KnowledgeObject.build(
        type="decision",
        title=entry.statement[:120],
        body={
            "kind": "engineering_wisdom",
            "lesson_id": entry.lesson_id,
            "statement": entry.statement,
            "category": entry.category,
            "status": entry.status,
            "supporting_outcomes_n": entry.supporting_outcomes_n,
            "org_scope": entry.org_scope,
            "pattern_id": entry.pattern_id,
            "last_validated_at": entry.last_validated_at,
        },
        source_snapshot_id=snapshot_id,
        evidence_refs=entry.evidence_refs,
        confidence=entry.confidence,
        object_id=lesson_object_id(entry.lesson_id),
    )


class LessonPublisher:
    """Publish organization lessons as versioned Knowledge Objects."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def publish(self, entry: WisdomEntry) -> KnowledgeObject | None:
        if not is_product_enabled("product.knowledge"):
            return None
        from venruk.product.knowledge import get_knowledge_service

        service = get_knowledge_service(project_root=self._root)
        obj = wisdom_to_knowledge_object(entry)
        if entry.status == "retired":
            existing = service.repository.get(obj.object_id)
            if existing is not None:
                service.repository.mark_object_stale(
                    obj.object_id, reason="lesson_retired"
                )
            return existing
        saved, _event = service.repository.upsert_fresh(obj)
        return saved


def publish_lesson_to_knowledge(
    project_root: Path | str,
    entry: WisdomEntry,
) -> KnowledgeObject | None:
    """P13 soft-dep seam — no-op when product.knowledge is OFF."""
    return LessonPublisher(project_root).publish(entry)
