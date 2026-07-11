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
CALIBRATION_MODEL_VERSION = "calibration-model/1.0"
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
        )

    def to_dict(self) -> dict[str, Any]:
        return {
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

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OutcomeRecord:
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
        )

    @classmethod
    def from_execution_event(
        cls,
        *,
        organization_id: str,
        metadata: dict[str, Any],
    ) -> OutcomeRecord:
        """Normalize ``execution.outcome.recorded`` event metadata."""
        session_id = str(metadata.get("session_id", ""))
        patch_id = str(metadata.get("patch_id", ""))
        explicit_id = str(metadata.get("outcome_id", ""))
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
            learning_metadata={
                "event_source": "execution.outcome.recorded",
                "session_id": session_id,
            },
            outcome_id=explicit_id,
        )
