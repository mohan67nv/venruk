"""Engineering Execution Program (EEP) — product package.

Implements `docs/PRODUCT_STRATEGY/IMPLEMENTATION/12_ENGINEERING_EXECUTION_PROGRAM.md`.
Consumes frozen VPAS capabilities only; registers as a product capability
(PC-06) in the non-VPAS ProductCapabilityRegistry.
"""
from venruk.product.execution.facade import (
    EngineeringExecutionService,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.ci_recovery import (
    CiGateStatus,
    CiRecoveryResult,
    CiRecoveryRuntime,
)
from venruk.product.execution.confidence import ExecutionConfidenceEngine
from venruk.product.execution.fix_planner import FixPlanner
from venruk.product.execution.git_runtime import GitApplyResult, GitRuntime
from venruk.product.execution.models import (
    CONFIDENCE_SCORE_VERSION,
    ENGINEERING_OUTCOME_VERSION,
    ENGINEERING_SESSION_VERSION,
    FIX_PLAN_VERSION,
    IMPACT_ANALYSIS_VERSION,
    OUTCOME_KINDS,
    PATCH_CANDIDATE_VERSION,
    ROOT_CAUSE_VERSION,
    SESSION_STATES,
    VALIDATION_RESULT_VERSION,
    ConfidenceScore,
    EngineeringOutcome,
    EngineeringSession,
    FixPlan,
    ImpactAnalysis,
    PatchCandidate,
    RootCause,
    ValidationResult,
)
from venruk.product.execution.patch_generator import PatchCandidateGenerator
from venruk.product.execution.patch_ranking import CandidateRanker

from venruk.product.execution.learning import ExecutionLearningRuntime
from venruk.product.execution.validation import ExecutionValidationRuntime

__all__ = [
    "CONFIDENCE_SCORE_VERSION",
    "ENGINEERING_OUTCOME_VERSION",
    "ENGINEERING_SESSION_VERSION",
    "FIX_PLAN_VERSION",
    "IMPACT_ANALYSIS_VERSION",
    "OUTCOME_KINDS",
    "PATCH_CANDIDATE_VERSION",
    "ROOT_CAUSE_VERSION",
    "SESSION_STATES",
    "VALIDATION_RESULT_VERSION",
    "CandidateRanker",
    "CiGateStatus",
    "CiRecoveryResult",
    "CiRecoveryRuntime",
    "ConfidenceScore",
    "EngineeringExecutionService",
    "EngineeringOutcome",
    "EngineeringSession",
    "ExecutionConfidenceEngine",
    "ExecutionLearningRuntime",
    "ExecutionValidationRuntime",
    "FixPlan",
    "FixPlanner",
    "GitApplyResult",
    "GitRuntime",
    "ImpactAnalysis",
    "PatchCandidate",
    "PatchCandidateGenerator",
    "RootCause",
    "ValidationResult",
    "get_execution_service",
    "reset_execution_service",
]
