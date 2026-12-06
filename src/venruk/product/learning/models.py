"""OLP DTOs — Organization Learning Program primitives (§15).

Product Primitive vocabulary from ``08_PRODUCT_PRIMITIVES.md``: Outcome,
Memory, Pattern, Wisdom. L1 ships OutcomeRecord; later phases add the rest.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

OUTCOME_RECORD_VERSION = "outcome-record/1.0"
ORGANIZATION_PATTERN_VERSION = "organization-pattern/1.0"
VALIDATION_VERDICT_VERSION = "validation-verdict/1.0"

VERDICT_TARGET_KINDS: tuple[str, ...] = ("recommendation", "prediction")
VERDICT_LABELS: tuple[str, ...] = ("accepted", "rejected", "ignored", "regression")
CALIBRATION_MODEL_VERSION = "calibration-model/1.0"

DEFAULT_CALIBRATION_MIN_SAMPLES = 20
CALIBRATION_MODEL_STATES: tuple[str, ...] = ("fitted", "active", "superseded")
DEFAULT_LESSON_CONFIDENCE_FLOOR = 0.75
WISDOM_ENTRY_STATES: tuple[str, ...] = ("proposed", "active", "retired")
WISDOM_CATEGORIES: tuple[str, ...] = (
    "ci_practice",
    "architecture",
    "security",
    "delivery",
    "process",
    "general",
)
WISDOM_ENTRY_VERSION = "wisdom-entry/1.0"
LEARNING_RUN_SUMMARY_VERSION = "learning-run-summary/1.0"
SEED_CORPUS_SCHEMA = "venruk-pr-issue-learning/1.0"

OUTCOME_SOURCES: tuple[str, ...] = (
    "execution",
    "seed_corpus",
    "knowledge",
    "decision_action",
    "ci_gate",
    "api",
)

OUTCOME_STATES: tuple[str, ...] = ("ingested", "memorized", "analyzed")

ORGANIZATION_PATTERN_VERSION = "organization-pattern/1.0"
LEARNING_RUN_SUMMARY_VERSION = "learning-run-summary/1.0"

PATTERN_KINDS: tuple[str, ...] = (
    "recurring_issue",
    "ci_failure",
    "recurring_decision",
    "knowledge_growth",
)

PATTERN_STATES: tuple[str, ...] = ("candidate", "confirmed", "retired")

DEFAULT_PATTERN_SUPPORT_THRESHOLD = 3
DEFAULT_OUTCOME_WINDOW_DAYS = 90


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _det_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]
    return f"{prefix}.{digest}"


@dataclass(frozen=True)
class OutcomeRecord:
    """Canonical engineering outcome primitive (§15)."""

    outcome_id: str
    source: str
    execution_ref: str
    repository: str
    commit: str
    branch: str
    engineer: str
    organization: str
    issue_type: str
    root_cause_ref: str
    fix_strategy: str
    validation_results: dict[str, Any]
    confidence_predicted: float
    final_outcome: str
    learning_metadata: dict[str, Any]
    recorded_at: str
    state: str = "ingested"
    schema_version: str = OUTCOME_RECORD_VERSION
    intent_id: str = ""
    external_ref: dict[str, Any] | None = None

    @classmethod
    def build(
        cls,
        *,
        source: str,
        organization: str = "default",
        execution_ref: str = "",
        repository: str = "",
        commit: str = "",
        branch: str = "",
        engineer: str = "system",
        issue_type: str = "",
        root_cause_ref: str = "",
        fix_strategy: str = "",
        validation_results: dict[str, Any] | None = None,
        confidence_predicted: float = 0.0,
        final_outcome: str = "",
        learning_metadata: dict[str, Any] | None = None,
        recorded_at: str = "",
        outcome_id: str = "",
        state: str = "ingested",
        intent_id: str = "",
        external_ref: dict[str, Any] | None = None,
    ) -> OutcomeRecord:
        if source not in OUTCOME_SOURCES:
            raise ValueError(f"Unknown outcome source: {source}")
        oid = outcome_id or _det_id("out", source, organization, execution_ref or root_cause_ref)
        return cls(
            outcome_id=oid,
            source=source,
            execution_ref=execution_ref,
            repository=repository,
            commit=commit,
            branch=branch,
            engineer=engineer,
            organization=organization,
            issue_type=issue_type,
            root_cause_ref=root_cause_ref,
            fix_strategy=fix_strategy,
            validation_results=dict(validation_results or {}),
            confidence_predicted=confidence_predicted,
            final_outcome=final_outcome,
            learning_metadata=dict(learning_metadata or {}),
            recorded_at=recorded_at or _now_iso(),
            state=state,
            intent_id=intent_id,
            external_ref=dict(external_ref) if external_ref else None,
        )

    def with_state(self, state: str, **metadata: Any) -> OutcomeRecord:
        if state not in OUTCOME_STATES:
            raise ValueError(f"Unknown outcome state: {state}")
        merged = {**self.learning_metadata, **metadata}
        return OutcomeRecord(
            outcome_id=self.outcome_id,
            source=self.source,
            execution_ref=self.execution_ref,
            repository=self.repository,
            commit=self.commit,
            branch=self.branch,
            engineer=self.engineer,
            organization=self.organization,
            issue_type=self.issue_type,
            root_cause_ref=self.root_cause_ref,
            fix_strategy=self.fix_strategy,
            validation_results=dict(self.validation_results),
            confidence_predicted=self.confidence_predicted,
            final_outcome=self.final_outcome,
            learning_metadata=merged,
            recorded_at=self.recorded_at,
            state=state,
            schema_version=self.schema_version,
            intent_id=self.intent_id,
            external_ref=self.external_ref,
        )

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "outcome_id": self.outcome_id,
            "source": self.source,
            "execution_ref": self.execution_ref,
            "repository": self.repository,
            "commit": self.commit,
            "branch": self.branch,
            "engineer": self.engineer,
            "organization": self.organization,
            "issue_type": self.issue_type,
            "root_cause_ref": self.root_cause_ref,
            "fix_strategy": self.fix_strategy,
            "validation_results": dict(self.validation_results),
            "confidence_predicted": self.confidence_predicted,
            "final_outcome": self.final_outcome,
            "learning_metadata": dict(self.learning_metadata),
            "recorded_at": self.recorded_at,
            "state": self.state,
            "schema_version": self.schema_version,
        }
        if self.intent_id:
            payload["intent_id"] = self.intent_id
        if self.external_ref is not None:
            payload["external_ref"] = dict(self.external_ref)
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OutcomeRecord:
        external = data.get("external_ref")
        return cls(
            outcome_id=str(data["outcome_id"]),
            source=str(data.get("source", "api")),
            execution_ref=str(data.get("execution_ref", "")),
            repository=str(data.get("repository", "")),
            commit=str(data.get("commit", "")),
            branch=str(data.get("branch", "")),
            engineer=str(data.get("engineer", "system")),
            organization=str(data.get("organization", "default")),
            issue_type=str(data.get("issue_type", "")),
            root_cause_ref=str(data.get("root_cause_ref", "")),
            fix_strategy=str(data.get("fix_strategy", "")),
            validation_results=dict(data.get("validation_results", {})),
            confidence_predicted=float(data.get("confidence_predicted", 0.0)),
            final_outcome=str(data.get("final_outcome", "")),
            learning_metadata=dict(data.get("learning_metadata", {})),
            recorded_at=str(data.get("recorded_at", _now_iso())),
            state=str(data.get("state", "ingested")),
            schema_version=str(data.get("schema_version", OUTCOME_RECORD_VERSION)),
            intent_id=str(data.get("intent_id", "")),
            external_ref=dict(external) if isinstance(external, dict) else None,
        )

    @classmethod
    def from_execution_event(
        cls,
        *,
        organization_id: str,
        metadata: dict[str, Any],
    ) -> OutcomeRecord:
        """Normalize ``execution.outcome.recorded`` event metadata."""
        from venruk.platform.intel_b2 import (
            attribution_from_payload,
            merge_learning_metadata_extensions,
        )

        session_id = str(metadata.get("session_id", ""))
        patch_id = str(metadata.get("patch_id", ""))
        explicit_id = str(metadata.get("outcome_id", ""))
        attribution = attribution_from_payload(metadata)
        learning_metadata = merge_learning_metadata_extensions(
            {
                "event_source": "execution.outcome.recorded",
                "session_id": session_id,
            },
            feedback_channel="execution",
            attribution_run_id=str(attribution.get("agent_run_id", "")) if attribution else "",
        )
        intent_id = str(metadata.get("intent_id", ""))
        external = metadata.get("external_ref")
        return cls.build(
            source="execution",
            organization=organization_id or str(metadata.get("organization", "default")),
            execution_ref=session_id,
            repository=str(metadata.get("repo", metadata.get("repository", ""))),
            commit=str(metadata.get("commit_sha", metadata.get("commit", ""))),
            branch=str(metadata.get("branch", "")),
            engineer=str(metadata.get("user", metadata.get("engineer", "system"))),
            issue_type="execution",
            root_cause_ref=patch_id or session_id,
            fix_strategy=str(metadata.get("final_outcome", "")),
            validation_results={
                "confidence_actual": metadata.get("confidence_actual"),
                "patch_id": patch_id,
            },
            confidence_predicted=float(metadata.get("confidence_predicted", 0.0)),
            final_outcome=str(metadata.get("final_outcome", "")),
            learning_metadata=learning_metadata,
            outcome_id=explicit_id,
            intent_id=intent_id,
            external_ref=dict(external) if isinstance(external, dict) else None,
        )


@dataclass(frozen=True)
class OrganizationPattern:
    """Discovered organization pattern from outcome window (§15, L2)."""

    pattern_id: str
    kind: str
    statement: str
    support_outcome_ids: tuple[str, ...]
    first_seen: str
    last_seen: str
    confidence: float
    evidence_refs: tuple[str, ...]
    organization: str = "default"
    state: str = "confirmed"
    schema_version: str = ORGANIZATION_PATTERN_VERSION

    @classmethod
    def build(
        cls,
        *,
        kind: str,
        statement: str,
        support_outcome_ids: tuple[str, ...],
        first_seen: str,
        last_seen: str,
        organization: str = "default",
        confidence: float = 0.0,
        evidence_refs: tuple[str, ...] = (),
        pattern_id: str = "",
        state: str = "confirmed",
    ) -> OrganizationPattern:
        if kind not in PATTERN_KINDS:
            raise ValueError(f"Unknown pattern kind: {kind}")
        pid = pattern_id or _det_id("pat", organization, kind, statement[:40])
        conf = confidence if confidence > 0 else min(0.95, len(support_outcome_ids) / 10.0)
        return cls(
            pattern_id=pid,
            kind=kind,
            statement=statement,
            support_outcome_ids=support_outcome_ids,
            first_seen=first_seen,
            last_seen=last_seen,
            confidence=round(conf, 4),
            evidence_refs=evidence_refs,
            organization=organization,
            state=state,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "kind": self.kind,
            "statement": self.statement,
            "support_outcome_ids": list(self.support_outcome_ids),
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
            "confidence": self.confidence,
            "evidence_refs": list(self.evidence_refs),
            "organization": self.organization,
            "state": self.state,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OrganizationPattern:
        return cls(
            pattern_id=str(data["pattern_id"]),
            kind=str(data.get("kind", "recurring_issue")),
            statement=str(data.get("statement", "")),
            support_outcome_ids=tuple(str(x) for x in data.get("support_outcome_ids", [])),
            first_seen=str(data.get("first_seen", _now_iso())),
            last_seen=str(data.get("last_seen", _now_iso())),
            confidence=float(data.get("confidence", 0.0)),
            evidence_refs=tuple(str(x) for x in data.get("evidence_refs", [])),
            organization=str(data.get("organization", "default")),
            state=str(data.get("state", "confirmed")),
            schema_version=str(data.get("schema_version", ORGANIZATION_PATTERN_VERSION)),
        )


@dataclass(frozen=True)
class LearningRunSummary:
    """Result of a session-scoped learning run (§15, L2)."""

    run_id: str
    session_id: str
    window_days: int
    organization: str
    outcomes_processed: int
    patterns_new: int
    patterns_updated: int
    validations_accepted: int = 0
    validations_rejected: int = 0
    validations_regressions: int = 0
    calibration_updates_n: int = 0
    lessons_new: int = 0
    lessons_retired: int = 0
    memory_growth: int = 0
    status: str = "completed"
    schema_version: str = LEARNING_RUN_SUMMARY_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "session_id": self.session_id,
            "window_days": self.window_days,
            "organization": self.organization,
            "outcomes_processed": self.outcomes_processed,
            "patterns": {"new": self.patterns_new, "updated": self.patterns_updated},
            "validations": {
                "accepted": self.validations_accepted,
                "rejected": self.validations_rejected,
                "regressions": self.validations_regressions,
            },
            "calibration_updates_n": self.calibration_updates_n,
            "lessons": {"new": self.lessons_new, "retired": self.lessons_retired},
            "memory_growth": self.memory_growth,
            "status": self.status,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LearningRunSummary:
        patterns = data.get("patterns", {})
        validations = data.get("validations", {})
        lessons = data.get("lessons", {})
        return cls(
            run_id=str(data["run_id"]),
            session_id=str(data.get("session_id", "")),
            window_days=int(data.get("window_days", DEFAULT_OUTCOME_WINDOW_DAYS)),
            organization=str(data.get("organization", "default")),
            outcomes_processed=int(data.get("outcomes_processed", 0)),
            patterns_new=int(patterns.get("new", data.get("patterns_new", 0))),
            patterns_updated=int(patterns.get("updated", data.get("patterns_updated", 0))),
            validations_accepted=int(validations.get("accepted", 0)),
            validations_rejected=int(validations.get("rejected", 0)),
            validations_regressions=int(validations.get("regressions", 0)),
            calibration_updates_n=int(data.get("calibration_updates_n", 0)),
            lessons_new=int(lessons.get("new", 0)),
            lessons_retired=int(lessons.get("retired", 0)),
            memory_growth=int(data.get("memory_growth", 0)),
            status=str(data.get("status", "completed")),
            schema_version=str(data.get("schema_version", LEARNING_RUN_SUMMARY_VERSION)),
        )


@dataclass(frozen=True)
class ValidationVerdict:
    """Recommendation or prediction validation result (§15, L3)."""

    verdict_id: str
    target_kind: str
    target_ref: str
    verdict: str
    regression: bool
    confidence_predicted: float
    confidence_actual: float
    organization: str
    outcome_id: str = ""
    evaluated_at: str = field(default_factory=_now_iso)
    schema_version: str = VALIDATION_VERDICT_VERSION

    @classmethod
    def build(
        cls,
        *,
        target_kind: str,
        target_ref: str,
        verdict: str,
        confidence_predicted: float,
        confidence_actual: float,
        organization: str = "default",
        regression: bool = False,
        outcome_id: str = "",
        verdict_id: str = "",
    ) -> ValidationVerdict:
        if target_kind not in VERDICT_TARGET_KINDS:
            raise ValueError(f"Unknown validation target kind: {target_kind}")
        if verdict not in VERDICT_LABELS:
            raise ValueError(f"Unknown verdict: {verdict}")
        vid = verdict_id or _det_id("vrd", target_kind, target_ref, outcome_id or verdict)
        return cls(
            verdict_id=vid,
            target_kind=target_kind,
            target_ref=target_ref,
            verdict=verdict,
            regression=regression,
            confidence_predicted=confidence_predicted,
            confidence_actual=confidence_actual,
            organization=organization,
            outcome_id=outcome_id,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict_id": self.verdict_id,
            "target_kind": self.target_kind,
            "target_ref": self.target_ref,
            "verdict": self.verdict,
            "regression": self.regression,
            "confidence_predicted": self.confidence_predicted,
            "confidence_actual": self.confidence_actual,
            "organization": self.organization,
            "outcome_id": self.outcome_id,
            "evaluated_at": self.evaluated_at,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ValidationVerdict:
        return cls(
            verdict_id=str(data["verdict_id"]),
            target_kind=str(data.get("target_kind", "recommendation")),
            target_ref=str(data.get("target_ref", "")),
            verdict=str(data.get("verdict", "ignored")),
            regression=bool(data.get("regression", False)),
            confidence_predicted=float(data.get("confidence_predicted", 0.0)),
            confidence_actual=float(data.get("confidence_actual", 0.0)),
            organization=str(data.get("organization", "default")),
            outcome_id=str(data.get("outcome_id", "")),
            evaluated_at=str(data.get("evaluated_at", _now_iso())),
            schema_version=str(data.get("schema_version", VALIDATION_VERDICT_VERSION)),
        )

    @property
    def accuracy(self) -> float:
        return round(1.0 - abs(self.confidence_predicted - self.confidence_actual), 4)


@dataclass(frozen=True)
class CalibrationModel:
    """Confidence calibration curve for P12 Confidence Engine (§15, L4)."""

    model_version: str
    strategy_class: str
    organization: str
    sample_n: int
    curve_points: tuple[dict[str, Any], ...]
    reliability_score: float
    calibration_factor: float
    fitted_at: str
    status: str = "active"
    schema_version: str = CALIBRATION_MODEL_VERSION

    @classmethod
    def build(
        cls,
        *,
        organization: str,
        strategy_class: str = "execution",
        sample_n: int,
        curve_points: tuple[dict[str, Any], ...],
        reliability_score: float,
        calibration_factor: float,
        model_version: str = "",
        status: str = "active",
    ) -> CalibrationModel:
        if status not in CALIBRATION_MODEL_STATES:
            raise ValueError(f"Unknown calibration model status: {status}")
        version = model_version or _det_id("cal", organization, strategy_class, str(sample_n))
        return cls(
            model_version=version,
            strategy_class=strategy_class,
            organization=organization,
            sample_n=sample_n,
            curve_points=curve_points,
            reliability_score=round(reliability_score, 4),
            calibration_factor=round(max(0.0, min(1.0, calibration_factor)), 4),
            fitted_at=_now_iso(),
            status=status,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_version": self.model_version,
            "strategy_class": self.strategy_class,
            "organization": self.organization,
            "sample_n": self.sample_n,
            "curve_points": [dict(p) for p in self.curve_points],
            "reliability_score": self.reliability_score,
            "calibration_factor": self.calibration_factor,
            "fitted_at": self.fitted_at,
            "status": self.status,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CalibrationModel:
        return cls(
            model_version=str(data["model_version"]),
            strategy_class=str(data.get("strategy_class", "execution")),
            organization=str(data.get("organization", "default")),
            sample_n=int(data.get("sample_n", 0)),
            curve_points=tuple(dict(p) for p in data.get("curve_points", [])),
            reliability_score=float(data.get("reliability_score", 0.0)),
            calibration_factor=float(data.get("calibration_factor", 1.0)),
            fitted_at=str(data.get("fitted_at", _now_iso())),
            status=str(data.get("status", "active")),
            schema_version=str(data.get("schema_version", CALIBRATION_MODEL_VERSION)),
        )


@dataclass(frozen=True)
class WisdomEntry:
    """Validated organization lesson distilled from patterns (§15, L5)."""

    lesson_id: str
    statement: str
    category: str
    supporting_outcomes_n: int
    evidence_refs: tuple[str, ...]
    confidence: float
    org_scope: str
    created_at: str
    last_validated_at: str
    pattern_id: str = ""
    status: str = "active"
    schema_version: str = WISDOM_ENTRY_VERSION

    @classmethod
    def build(
        cls,
        *,
        statement: str,
        category: str,
        supporting_outcomes_n: int,
        evidence_refs: tuple[str, ...],
        confidence: float,
        org_scope: str = "default",
        pattern_id: str = "",
        lesson_id: str = "",
        status: str = "active",
        created_at: str = "",
        last_validated_at: str = "",
    ) -> WisdomEntry:
        if status not in WISDOM_ENTRY_STATES:
            raise ValueError(f"Unknown wisdom entry status: {status}")
        if category not in WISDOM_CATEGORIES:
            raise ValueError(f"Unknown wisdom category: {category}")
        lid = lesson_id or _det_id("les", org_scope, pattern_id or statement[:40])
        now = _now_iso()
        return cls(
            lesson_id=lid,
            statement=statement,
            category=category,
            supporting_outcomes_n=supporting_outcomes_n,
            evidence_refs=evidence_refs,
            confidence=round(max(0.0, min(1.0, confidence)), 4),
            org_scope=org_scope,
            created_at=created_at or now,
            last_validated_at=last_validated_at or now,
            pattern_id=pattern_id,
            status=status,
        )

    def with_status(self, status: str, *, validated_at: str = "") -> WisdomEntry:
        if status not in WISDOM_ENTRY_STATES:
            raise ValueError(f"Unknown wisdom entry status: {status}")
        return WisdomEntry(
            lesson_id=self.lesson_id,
            statement=self.statement,
            category=self.category,
            supporting_outcomes_n=self.supporting_outcomes_n,
            evidence_refs=self.evidence_refs,
            confidence=self.confidence,
            org_scope=self.org_scope,
            created_at=self.created_at,
            last_validated_at=validated_at or _now_iso(),
            pattern_id=self.pattern_id,
            status=status,
            schema_version=self.schema_version,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "lesson_id": self.lesson_id,
            "statement": self.statement,
            "category": self.category,
            "supporting_outcomes_n": self.supporting_outcomes_n,
            "evidence_refs": list(self.evidence_refs),
            "confidence": self.confidence,
            "org_scope": self.org_scope,
            "status": self.status,
            "created_at": self.created_at,
            "last_validated_at": self.last_validated_at,
            "pattern_id": self.pattern_id,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WisdomEntry:
        return cls(
            lesson_id=str(data["lesson_id"]),
            statement=str(data.get("statement", "")),
            category=str(data.get("category", "general")),
            supporting_outcomes_n=int(data.get("supporting_outcomes_n", 0)),
            evidence_refs=tuple(str(x) for x in data.get("evidence_refs", [])),
            confidence=float(data.get("confidence", 0.0)),
            org_scope=str(data.get("org_scope", "default")),
            status=str(data.get("status", "active")),
            created_at=str(data.get("created_at", _now_iso())),
            last_validated_at=str(data.get("last_validated_at", _now_iso())),
            pattern_id=str(data.get("pattern_id", "")),
            schema_version=str(data.get("schema_version", WISDOM_ENTRY_VERSION)),
        )
