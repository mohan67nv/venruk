"""Organization Learning Program (OLP) — product package.

Implements `docs/PRODUCT_STRATEGY/IMPLEMENTATION/14_ORGANIZATION_LEARNING_PROGRAM.md`.
Consumes frozen VPAS + Gen3 ``learning/`` only; registers as PC-08 in the
non-VPAS ProductCapabilityRegistry.
"""
from venruk.product.learning.calibration import (
    CalibrationFitResult,
    ConfidenceCalibrator,
    resolve_calibration_factor,
)
from venruk.product.learning.facade import (
    OrganizationLearningService,
    get_learning_service,
    reset_learning_service,
)
from venruk.product.learning.learning_runtime import LearningRuntime
from venruk.product.learning.lesson_publishing import (
    LESSON_SNAPSHOT_ID,
    LessonPublisher,
    lesson_object_id,
    publish_lesson_to_knowledge,
    wisdom_to_knowledge_object,
)
from venruk.product.learning.memory_update import MemoryUpdateService, repo_fingerprint
from venruk.product.learning.models import (
    CALIBRATION_MODEL_VERSION,
    DEFAULT_CALIBRATION_MIN_SAMPLES,
    DEFAULT_LESSON_CONFIDENCE_FLOOR,
    DEFAULT_OUTCOME_WINDOW_DAYS,
    DEFAULT_PATTERN_SUPPORT_THRESHOLD,
    LEARNING_RUN_SUMMARY_VERSION,
    ORGANIZATION_PATTERN_VERSION,
    OUTCOME_RECORD_VERSION,
    OUTCOME_SOURCES,
    OUTCOME_STATES,
    PATTERN_KINDS,
    SEED_CORPUS_SCHEMA,
    VALIDATION_VERDICT_VERSION,
    VERDICT_LABELS,
    VERDICT_TARGET_KINDS,
    WISDOM_ENTRY_VERSION,
    WISDOM_CATEGORIES,
    CalibrationModel,
    LearningRunSummary,
    OrganizationPattern,
    OutcomeRecord,
    ValidationVerdict,
    WisdomEntry,
)
from venruk.product.learning.outcome_runtime import (
    OutcomeRuntime,
    ensure_outcome_runtime,
    reset_outcome_runtime_registry,
)
from venruk.product.learning.patterns import PatternDiscoveryService
from venruk.product.learning.prediction_validation import (
    PredictionValidationResult,
    PredictionValidator,
)
from venruk.product.learning.recommendation_validation import (
    RecommendationValidationResult,
    RecommendationValidator,
)
from venruk.product.learning.readiness import (
    GEN10_CAPABILITY_IDS,
    GEN10_READINESS_VERSION,
    build_gen10_readiness_report,
)
from venruk.product.learning.seed_ingest import SeedCorpusIngestor, SeedIngestResult
from venruk.product.learning.store import LearningRepository
from venruk.product.learning.wisdom import (
    WisdomDistillResult,
    WisdomService,
    load_wisdom_for_bundle,
)

__all__ = [
    "CALIBRATION_MODEL_VERSION",
    "CalibrationFitResult",
    "CalibrationModel",
    "ConfidenceCalibrator",
    "DEFAULT_CALIBRATION_MIN_SAMPLES",
    "DEFAULT_LESSON_CONFIDENCE_FLOOR",
    "DEFAULT_OUTCOME_WINDOW_DAYS",
    "DEFAULT_PATTERN_SUPPORT_THRESHOLD",
    "GEN10_CAPABILITY_IDS",
    "GEN10_READINESS_VERSION",
    "LEARNING_RUN_SUMMARY_VERSION",
    "ORGANIZATION_PATTERN_VERSION",
    "OUTCOME_RECORD_VERSION",
    "OUTCOME_SOURCES",
    "OUTCOME_STATES",
    "PATTERN_KINDS",
    "SEED_CORPUS_SCHEMA",
    "VALIDATION_VERDICT_VERSION",
    "VERDICT_LABELS",
    "VERDICT_TARGET_KINDS",
    "WISDOM_CATEGORIES",
    "WISDOM_ENTRY_VERSION",
    "LearningRepository",
    "LearningRunSummary",
    "LearningRuntime",
    "LessonPublisher",
    "LESSON_SNAPSHOT_ID",
    "MemoryUpdateService",
    "OrganizationLearningService",
    "OrganizationPattern",
    "OutcomeRecord",
    "OutcomeRuntime",
    "PatternDiscoveryService",
    "PredictionValidationResult",
    "PredictionValidator",
    "RecommendationValidationResult",
    "RecommendationValidator",
    "SeedCorpusIngestor",
    "SeedIngestResult",
    "ValidationVerdict",
    "WisdomDistillResult",
    "WisdomEntry",
    "WisdomService",
    "ensure_outcome_runtime",
    "build_gen10_readiness_report",
    "get_learning_service",
    "lesson_object_id",
    "repo_fingerprint",
    "reset_learning_service",
    "reset_outcome_runtime_registry",
    "resolve_calibration_factor",
    "load_wisdom_for_bundle",
    "publish_lesson_to_knowledge",
    "wisdom_to_knowledge_object",
]
