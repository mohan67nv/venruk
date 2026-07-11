"""Wisdom Service — distill validated lessons from patterns (L5)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.product.feature_flags import is_product_enabled
from venruk.product.learning.models import (
    DEFAULT_LESSON_CONFIDENCE_FLOOR,
    DEFAULT_PATTERN_SUPPORT_THRESHOLD,
    OrganizationPattern,
    OutcomeRecord,
    WisdomEntry,
)
from venruk.product.learning.store import LearningRepository

_PATTERN_KIND_TO_CATEGORY: dict[str, str] = {
    "ci_failure": "ci_practice",
    "recurring_issue": "process",
    "recurring_decision": "architecture",
    "knowledge_growth": "general",
}


@dataclass(frozen=True)
class WisdomDistillResult:
    entries: tuple[WisdomEntry, ...]
    new_n: int
    retired_n: int
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "new_n": self.new_n,
            "retired_n": self.retired_n,
            "reason": self.reason,
            "count": len(self.entries),
        }


class WisdomService:
    """Distill evidence-backed lessons from confirmed organization patterns."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        store: LearningRepository | None = None,
        support_threshold: int = DEFAULT_PATTERN_SUPPORT_THRESHOLD,
        confidence_floor: float = DEFAULT_LESSON_CONFIDENCE_FLOOR,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store = store or LearningRepository(self._root)
        self._threshold = support_threshold
        self._floor = confidence_floor

    def distill(
        self,
        patterns: list[OrganizationPattern],
        outcomes: list[OutcomeRecord],
        *,
        organization: str,
    ) -> WisdomDistillResult:
        """Create, refresh, or retire lessons when wisdom flag is ON."""
        if not is_product_enabled("product.learning.wisdom"):
            active = self._store.list_wisdom(organization=organization, status="active")
            return WisdomDistillResult(
                entries=tuple(active),
                new_n=0,
                retired_n=0,
                reason="wisdom_flag_disabled",
            )

        eligible = {
            p.pattern_id: p
            for p in patterns
            if p.organization == organization
            and p.state == "confirmed"
            and len(p.support_outcome_ids) >= self._threshold
            and self._lesson_confidence(p) >= self._floor
        }
        existing_active = {
            e.lesson_id: e
            for e in self._store.list_wisdom(organization=organization, status="active")
        }
        by_pattern = {e.pattern_id: e for e in existing_active.values() if e.pattern_id}

        new_n = 0
        retired_n = 0
        produced: list[WisdomEntry] = []

        for pattern_id, pattern in eligible.items():
            if self._contradicted(pattern, outcomes):
                prior = by_pattern.get(pattern_id)
                if prior is not None:
                    retired = prior.with_status("retired")
                    self._persist_lesson(retired, emit_status="retired")
                    retired_n += 1
                continue

            prior = by_pattern.get(pattern_id)
            entry = self._build_lesson(pattern)
            if prior is None:
                self._persist_lesson(entry, emit_status="active")
                new_n += 1
                produced.append(entry)
            else:
                refreshed = WisdomEntry.build(
                    statement=entry.statement,
                    category=entry.category,
                    supporting_outcomes_n=entry.supporting_outcomes_n,
                    evidence_refs=entry.evidence_refs,
                    confidence=entry.confidence,
                    org_scope=entry.org_scope,
                    pattern_id=entry.pattern_id,
                    lesson_id=prior.lesson_id,
                    status="active",
                    created_at=prior.created_at,
                )
                self._persist_lesson(refreshed, emit_status="active")
                produced.append(refreshed)

        active_pattern_ids = set(eligible.keys())
        for lesson in existing_active.values():
            if not lesson.pattern_id or lesson.pattern_id in active_pattern_ids:
                continue
            retired = lesson.with_status("retired")
            self._persist_lesson(retired, emit_status="retired")
            retired_n += 1

        return WisdomDistillResult(
            entries=tuple(produced),
            new_n=new_n,
            retired_n=retired_n,
        )

    def list_active(self, *, organization: str = "default") -> list[WisdomEntry]:
        return self._store.list_wisdom(organization=organization, status="active")

    def _lesson_confidence(self, pattern: OrganizationPattern) -> float:
        support_n = len(pattern.support_outcome_ids)
        if support_n < self._threshold:
            return 0.0
        support_ratio = support_n / max(self._threshold, 1)
        blended = max(pattern.confidence, support_ratio * self._floor)
        return round(min(0.95, blended), 4)

    def _build_lesson(self, pattern: OrganizationPattern) -> WisdomEntry:
        support_n = len(pattern.support_outcome_ids)
        category = _PATTERN_KIND_TO_CATEGORY.get(pattern.kind, "general")
        statement = (
            f"Organization lesson: {pattern.statement} "
            f"(confidence {self._lesson_confidence(pattern):.2f})"
        )
        return WisdomEntry.build(
            statement=statement,
            category=category,
            supporting_outcomes_n=support_n,
            evidence_refs=pattern.evidence_refs or pattern.support_outcome_ids[:5],
            confidence=self._lesson_confidence(pattern),
            org_scope=pattern.organization,
            pattern_id=pattern.pattern_id,
        )

    def _contradicted(
        self, pattern: OrganizationPattern, outcomes: list[OutcomeRecord]
    ) -> bool:
        """Retire when regressions dominate supporting issue class in the window."""
        issue_keys = {pattern.statement.split(":")[0].strip().lower()}
        if pattern.support_outcome_ids:
            related = [
                o
                for o in outcomes
                if o.outcome_id in pattern.support_outcome_ids
                or (o.issue_type and o.issue_type in pattern.statement)
            ]
        else:
            related = [o for o in outcomes if o.organization == pattern.organization]
        if not related:
            return False
        regressions = sum(1 for o in related if o.final_outcome == "regression")
        successes = sum(
            1 for o in related if o.final_outcome in ("improvement", "merged")
        )
        _ = issue_keys
        return regressions > successes and regressions >= self._threshold

    def _persist_lesson(self, entry: WisdomEntry, *, emit_status: str) -> None:
        self._store.append_wisdom(entry)
        self._store.emit_event(
            "learning.lesson.recorded",
            {
                "lesson_id": entry.lesson_id,
                "statement": entry.statement,
                "evidence_n": entry.supporting_outcomes_n,
                "status": emit_status,
                "category": entry.category,
                "confidence": entry.confidence,
            },
        )
        self._publish_lesson(entry)
        self._emit_lesson_bus(entry, emit_status=emit_status)

    def _publish_lesson(self, entry: WisdomEntry) -> None:
        from venruk.product.learning.lesson_publishing import publish_lesson_to_knowledge

        publish_lesson_to_knowledge(self._root, entry)

    def _emit_lesson_bus(self, entry: WisdomEntry, *, emit_status: str) -> None:
        try:
            from venruk.platform.event_bus import get_outcome_event_bus
            from venruk.platform.outcome_contracts import OutcomeEvent

            get_outcome_event_bus().publish(
                OutcomeEvent(
                    organization_id=entry.org_scope,
                    recommendation_id=entry.lesson_id,
                    recommendation_title=entry.statement[:80],
                    outcome_type="learning.lesson.recorded",
                    source="product.learning",
                    metadata={
                        "lesson_id": entry.lesson_id,
                        "status": emit_status,
                        "category": entry.category,
                        "evidence_n": entry.supporting_outcomes_n,
                    },
                )
            )
        except Exception:
            pass


def load_wisdom_for_bundle(
    project_root: Path | str,
    *,
    organization: str = "default",
) -> tuple[dict[str, Any], ...]:
    """Read path for ENG-0100 bundle enrichment (no coordinator change)."""
    if not is_product_enabled("product.learning.wisdom"):
        return ()
    entries = LearningRepository(project_root).list_wisdom(
        organization=organization, status="active"
    )
    return tuple(e.to_dict() for e in entries)
