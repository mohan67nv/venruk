"""Organization Learning Program (OLP) — product package.

Implements `docs/PRODUCT_STRATEGY/IMPLEMENTATION/14_ORGANIZATION_LEARNING_PROGRAM.md`.
Consumes frozen VPAS + Gen3 ``learning/`` only; registers as PC-08 in the
non-VPAS ProductCapabilityRegistry.
"""
from venruk.product.learning.facade import (
    OrganizationLearningService,
    get_learning_service,
    reset_learning_service,
)
from venruk.product.learning.memory_update import MemoryUpdateService, repo_fingerprint
from venruk.product.learning.models import (
    OUTCOME_RECORD_VERSION,
    OUTCOME_SOURCES,
    OUTCOME_STATES,
    SEED_CORPUS_SCHEMA,
    OutcomeRecord,
)
from venruk.product.learning.outcome_runtime import (
    OutcomeRuntime,
    ensure_outcome_runtime,
    reset_outcome_runtime_registry,
)
from venruk.product.learning.seed_ingest import SeedCorpusIngestor, SeedIngestResult
from venruk.product.learning.store import LearningRepository

__all__ = [
    "OUTCOME_RECORD_VERSION",
    "OUTCOME_SOURCES",
    "OUTCOME_STATES",
    "SEED_CORPUS_SCHEMA",
    "LearningRepository",
    "MemoryUpdateService",
    "OrganizationLearningService",
    "OutcomeRecord",
    "OutcomeRuntime",
    "SeedCorpusIngestor",
    "SeedIngestResult",
    "ensure_outcome_runtime",
    "get_learning_service",
    "repo_fingerprint",
    "reset_learning_service",
    "reset_outcome_runtime_registry",
]
