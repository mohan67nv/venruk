"""EEP DTOs — Engineering Execution Program primitives (§15 of program doc).

All DTOs are frozen dataclasses using Product Primitive vocabulary verbatim
(`08_PRODUCT_PRIMITIVES.md`): Engineering Session, Root Cause, Fix Plan,
Patch Candidate, Validation Result, Confidence Score, Engineering Outcome.

Versioned schemas follow the existing product route convention
(``{"status": "ok", "schema": "<dto>/1.0", ...}``).
"""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

ENGINEERING_SESSION_VERSION = "engineering-session/1.0"
ROOT_CAUSE_VERSION = "root-cause/1.0"
IMPACT_ANALYSIS_VERSION = "impact-analysis/1.0"
FIX_PLAN_VERSION = "fix-plan/1.0"
PATCH_CANDIDATE_VERSION = "patch-candidate/1.0"
VALIDATION_RESULT_VERSION = "validation-result/1.0"
CONFIDENCE_SCORE_VERSION = "confidence-score/1.0"
ENGINEERING_OUTCOME_VERSION = "engineering-outcome/1.0"

# Session state machine (§16) — awaiting_approval / attempts reuse RemediationStore.
SESSION_STATES: tuple[str, ...] = (
    "open",
    "analyzing",
    "planning",
    "patching",
    "validating",
    "awaiting_approval",
    "applying",
    "ci_watch",
    "closed",
    "failed",
)

_SESSION_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "open": ("analyzing", "closed", "failed"),
    "analyzing": ("planning", "closed", "failed"),
    "planning": ("patching", "closed", "failed"),
    "patching": ("validating", "closed", "failed"),
    "validating": ("awaiting_approval", "applying", "closed", "failed"),
    "awaiting_approval": ("applying", "closed", "failed"),
    "applying": ("ci_watch", "closed", "failed"),
    "ci_watch": ("patching", "closed", "failed"),  # one recovery loop back (§7.11)
    "closed": (),
    "failed": (),
}

OUTCOME_KINDS: tuple[str, ...] = (
    "merged",
    "rejected",
    "regression",
    "rollback",
    "improvement",
    "deferred",
)

RECOMMENDED_ACTIONS: tuple[str, ...] = ("auto_apply", "human_review", "discard")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _det_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]
    return f"{prefix}.{digest}"


def is_valid_session_transition(current: str, target: str) -> bool:
    return target in _SESSION_TRANSITIONS.get(current, ())


@dataclass(frozen=True)
class EngineeringSession:
    """Top-level Product Primitive binding one execution run (§17)."""

    session_id: str
    repository: str
    commit_sha: str
    branch: str
    workspace_snapshot_id: str
    organization: str
    user: str
    trigger: str  # pr.opened | ci.failed | cli
    trace_id: str
    feature_flags: tuple[str, ...] = ()
    status: str = "open"
    created_at: str = field(default_factory=_now_iso)
    closed_at: str = ""
    outcome_id: str = ""
    trace: tuple[dict[str, Any], ...] = ()
    version: str = ENGINEERING_SESSION_VERSION

    @classmethod
    def open(
        cls,
        *,
        repository: str,
        commit_sha: str = "",
        branch: str = "",
        organization: str = "default",
        user: str = "anonymous",
        trigger: str = "cli",
        workspace_snapshot_id: str = "",
        feature_flags: tuple[str, ...] = (),
    ) -> EngineeringSession:
        sid = f"exs.{uuid.uuid4().hex[:12]}"
        return cls(
            session_id=sid,
            repository=repository,
            commit_sha=commit_sha,
            branch=branch,
            workspace_snapshot_id=workspace_snapshot_id,
            organization=organization,
            user=user,
            trigger=trigger,
            trace_id=f"trace.{sid}",
            feature_flags=feature_flags,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "repository": self.repository,
            "commit_sha": self.commit_sha,
            "branch": self.branch,
            "workspace_snapshot_id": self.workspace_snapshot_id,
            "organization": self.organization,
            "user": self.user,
            "trigger": self.trigger,
            "trace_id": self.trace_id,
            "feature_flags": list(self.feature_flags),
            "status": self.status,
            "created_at": self.created_at,
            "closed_at": self.closed_at,
            "outcome_id": self.outcome_id,
            "trace": [dict(t) for t in self.trace],
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EngineeringSession:
        return cls(
            session_id=str(data["session_id"]),
            repository=str(data.get("repository", "")),
            commit_sha=str(data.get("commit_sha", "")),
            branch=str(data.get("branch", "")),
            workspace_snapshot_id=str(data.get("workspace_snapshot_id", "")),
            organization=str(data.get("organization", "default")),
            user=str(data.get("user", "anonymous")),
            trigger=str(data.get("trigger", "cli")),
            trace_id=str(data.get("trace_id", "")),
            feature_flags=tuple(data.get("feature_flags", ())),
            status=str(data.get("status", "open")),
            created_at=str(data.get("created_at", "")),
            closed_at=str(data.get("closed_at", "")),
            outcome_id=str(data.get("outcome_id", "")),
            trace=tuple(dict(t) for t in data.get("trace", ())),
            version=str(data.get("version", ENGINEERING_SESSION_VERSION)),
        )


@dataclass(frozen=True)
class RootCause:
    """Scanner-independent Root Cause folding one or more findings."""

    root_cause_id: str
    session_id: str
    title: str
    folded_finding_ids: tuple[str, ...]
    category: str
    evidence_refs: tuple[str, ...] = ()
    confidence: float = 0.0
    impact_ref: str = ""
    severity: str = "medium"
    version: str = ROOT_CAUSE_VERSION

    @classmethod
    def build(
        cls,
        *,
        session_id: str,
        title: str,
        folded_finding_ids: tuple[str, ...],
        category: str,
        evidence_refs: tuple[str, ...] = (),
        confidence: float = 0.0,
        severity: str = "medium",
    ) -> RootCause:
        rid = _det_id("exrc", session_id, category, title)
        return cls(
            root_cause_id=rid,
            session_id=session_id,
            title=title,
            folded_finding_ids=folded_finding_ids,
            category=category,
            evidence_refs=evidence_refs,
            confidence=confidence,
            severity=severity,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_cause_id": self.root_cause_id,
            "session_id": self.session_id,
            "title": self.title,
            "folded_finding_ids": list(self.folded_finding_ids),
            "category": self.category,
            "evidence_refs": list(self.evidence_refs),
            "confidence": self.confidence,
            "impact_ref": self.impact_ref,
            "severity": self.severity,
            "version": self.version,
        }


@dataclass(frozen=True)
class ImpactAnalysis:
    """Blast radius annotation for one Root Cause."""

    root_cause_id: str
    affected_components: tuple[str, ...] = ()
    reachability: str = "unknown"  # reachable | unreachable | unknown
    attack_paths_n: int = 0
    blast_radius_score: float = 0.0
    version: str = IMPACT_ANALYSIS_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_cause_id": self.root_cause_id,
            "affected_components": list(self.affected_components),
            "reachability": self.reachability,
            "attack_paths_n": self.attack_paths_n,
            "blast_radius_score": self.blast_radius_score,
            "version": self.version,
        }


@dataclass(frozen=True)
class FixPlan:
    """Repair strategy for one Root Cause (owner of the FixPlan primitive)."""

    fix_plan_id: str
    root_cause_id: str
    repair_strategy: str
    priority: str = "medium"
    dependencies: tuple[str, ...] = ()
    affected_components: tuple[str, ...] = ()
    risk: str = "medium"
    expected_outcome: str = ""
    version: str = FIX_PLAN_VERSION

    @classmethod
    def build(
        cls,
        *,
        root_cause_id: str,
        repair_strategy: str,
        priority: str = "medium",
        dependencies: tuple[str, ...] = (),
        affected_components: tuple[str, ...] = (),
        risk: str = "medium",
        expected_outcome: str = "",
    ) -> FixPlan:
        fid = _det_id("exfp", root_cause_id, repair_strategy)
        return cls(
            fix_plan_id=fid,
            root_cause_id=root_cause_id,
            repair_strategy=repair_strategy,
            priority=priority,
            dependencies=dependencies,
            affected_components=affected_components,
            risk=risk,
            expected_outcome=expected_outcome,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "fix_plan_id": self.fix_plan_id,
            "root_cause_id": self.root_cause_id,
            "repair_strategy": self.repair_strategy,
            "priority": self.priority,
            "dependencies": list(self.dependencies),
            "affected_components": list(self.affected_components),
            "risk": self.risk,
            "expected_outcome": self.expected_outcome,
            "version": self.version,
        }


@dataclass(frozen=True)
class PatchCandidate:
    """One generated candidate diff for a Fix Plan (rank 1 = best)."""

    patch_id: str
    fix_plan_id: str
    rank: int
    diff: str
    complexity: str = "low"
    performance_impact: str = "neutral"
    architecture_impact: str = "none"
    security_impact: str = "neutral"
    generation_confidence: float = 0.0
    version: str = PATCH_CANDIDATE_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "fix_plan_id": self.fix_plan_id,
            "rank": self.rank,
            "diff": self.diff,
            "complexity": self.complexity,
            "performance_impact": self.performance_impact,
            "architecture_impact": self.architecture_impact,
            "security_impact": self.security_impact,
            "generation_confidence": self.generation_confidence,
            "version": self.version,
        }


@dataclass(frozen=True)
class ValidationResult:
    """Multi-stage validation verdicts for one Patch Candidate."""

    patch_id: str
    compile: bool = False
    tests: bool = False
    security: bool = False
    architecture: bool = False
    benchmarks: bool = False
    regression: bool = False
    quality_gates: bool = False
    passed: bool = False
    details: dict[str, Any] = field(default_factory=dict)
    version: str = VALIDATION_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "compile": self.compile,
            "tests": self.tests,
            "security": self.security,
            "architecture": self.architecture,
            "benchmarks": self.benchmarks,
            "regression": self.regression,
            "quality_gates": self.quality_gates,
            "passed": self.passed,
            "details": dict(self.details),
            "version": self.version,
        }


@dataclass(frozen=True)
class ConfidenceScore:
    """Execution confidence per candidate; drives the policy gate (§7.9)."""

    patch_id: str
    historical_success: float = 0.0
    repository_similarity: float = 0.0
    architecture: float = 0.0
    regression_risk: float = 0.0
    validation: float = 0.0
    security: float = 0.0
    coverage: float = 0.0
    overall: float = 0.0
    recommended_action: str = "discard"  # auto_apply | human_review | discard
    version: str = CONFIDENCE_SCORE_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "historical_success": self.historical_success,
            "repository_similarity": self.repository_similarity,
            "architecture": self.architecture,
            "regression_risk": self.regression_risk,
            "validation": self.validation,
            "security": self.security,
            "coverage": self.coverage,
            "overall": self.overall,
            "recommended_action": self.recommended_action,
            "version": self.version,
        }


@dataclass(frozen=True)
class EngineeringOutcome:
    """Final recorded result of a session — Gen10 evidence seed (Program 14)."""

    outcome_id: str
    session_id: str
    patch_id: str
    final_outcome: str  # OUTCOME_KINDS
    pr_url: str = ""
    confidence_predicted: float = 0.0
    confidence_actual: float = 0.0
    learning_metadata: dict[str, Any] = field(default_factory=dict)
    recorded_at: str = field(default_factory=_now_iso)
    version: str = ENGINEERING_OUTCOME_VERSION

    @classmethod
    def build(
        cls,
        *,
        session_id: str,
        final_outcome: str,
        patch_id: str = "",
        pr_url: str = "",
        confidence_predicted: float = 0.0,
        confidence_actual: float = 0.0,
        learning_metadata: dict[str, Any] | None = None,
    ) -> EngineeringOutcome:
        if final_outcome not in OUTCOME_KINDS:
            raise ValueError(f"final_outcome must be one of {OUTCOME_KINDS}, got {final_outcome!r}")
        oid = _det_id("exo", session_id, patch_id, final_outcome)
        return cls(
            outcome_id=oid,
            session_id=session_id,
            patch_id=patch_id,
            final_outcome=final_outcome,
            pr_url=pr_url,
            confidence_predicted=confidence_predicted,
            confidence_actual=confidence_actual,
            learning_metadata=learning_metadata or {},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "outcome_id": self.outcome_id,
            "session_id": self.session_id,
            "patch_id": self.patch_id,
            "final_outcome": self.final_outcome,
            "pr_url": self.pr_url,
            "confidence_predicted": self.confidence_predicted,
            "confidence_actual": self.confidence_actual,
            "learning_metadata": dict(self.learning_metadata),
            "recorded_at": self.recorded_at,
            "version": self.version,
        }
