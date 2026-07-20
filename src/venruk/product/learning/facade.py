"""OrganizationLearningService — OLP product facade (L1).

Pattern: ``product/knowledge/facade.py`` (PC-07). Consumes VPAS through
coordinator seams and Gen3 ``LearningFabric`` only — no duplicate orchestrator.

Feature flag: ``product.learning`` (whole program, §22).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.product.learning.learning_runtime import LearningRuntime
from venruk.product.learning.models import (
    LEARNING_RUN_SUMMARY_VERSION,
    ORGANIZATION_PATTERN_VERSION,
    VALIDATION_VERDICT_VERSION,
    WISDOM_ENTRY_VERSION,
    LearningRunSummary,
    OrganizationPattern,
    OutcomeRecord,
    ValidationVerdict,
    WisdomEntry,
)
from venruk.product.learning.outcome_runtime import OutcomeRuntime, ensure_outcome_runtime
from venruk.product.learning.seed_ingest import SeedCorpusIngestor, SeedIngestResult
from venruk.product.learning.store import LearningRepository


class OrganizationLearningService:
    """OLP product facade (feature flag: product.learning)."""

    PRODUCT_ID = "PC-08"

    def __init__(
        self,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        self._root = Path(project_root or ".").resolve()
        self._store = LearningRepository(self._root)
        self._runtime = OutcomeRuntime(self._root, store=self._store)
        self._seed = SeedCorpusIngestor(self._root, runtime=self._runtime, store=self._store)
        self._learning = LearningRuntime(self._root, store=self._store)

    def ingest_outcome(self, record: OutcomeRecord) -> OutcomeRecord:
        """Ingest a normalized outcome (API / non-event sources)."""
        return self._runtime.ingest(record)

    def ingest_outcome_dict(self, payload: dict[str, Any]) -> OutcomeRecord:
        data = dict(payload)
        data.setdefault("source", "api")
        if data.get("outcome_id"):
            record = OutcomeRecord.from_dict(data)
        else:
            record = OutcomeRecord.build(
                source=str(data.get("source", "api")),
                organization=str(data.get("organization", "default")),
                execution_ref=str(data.get("execution_ref", "")),
                repository=str(data.get("repository", "")),
                commit=str(data.get("commit", "")),
                branch=str(data.get("branch", "")),
                engineer=str(data.get("engineer", "system")),
                issue_type=str(data.get("issue_type", "")),
                root_cause_ref=str(data.get("root_cause_ref", "")),
                fix_strategy=str(data.get("fix_strategy", "")),
                validation_results=dict(data.get("validation_results", {})),
                confidence_predicted=float(data.get("confidence_predicted", 0.0)),
                final_outcome=str(data.get("final_outcome", "")),
                learning_metadata=dict(data.get("learning_metadata", {})),
            )
        return self.ingest_outcome(record)

    def list_outcomes(
        self,
        *,
        organization: str | None = None,
        source: str | None = None,
    ) -> list[OutcomeRecord]:
        return self._runtime.list_outcomes(organization=organization, source=source)

    def ingest_seed_corpus(self, *, force: bool = False) -> SeedIngestResult:
        """Idempotent PR-learning dataset ingestion."""
        return self._seed.ingest(force=force)

    def run_learning(
        self,
        *,
        organization: str = "default",
        window_days: int | None = None,
        repository: str = "",
    ) -> LearningRunSummary:
        """Trigger a session-scoped learning run (L2)."""
        from venruk.product.learning.models import DEFAULT_OUTCOME_WINDOW_DAYS

        return self._learning.run(
            organization=organization,
            window_days=window_days or DEFAULT_OUTCOME_WINDOW_DAYS,
            repository=repository or self._root.name,
        )

    def list_patterns(
        self, *, organization: str | None = None
    ) -> list[OrganizationPattern]:
        return self._learning.list_patterns(organization=organization)

    def learning_summary(self, *, organization: str = "default") -> dict[str, Any]:
        """Payload for ``venruk learn`` and GET /summary."""
        return self._learning.summary_payload(organization=organization)

    def validation_report(self, *, organization: str | None = None) -> dict[str, Any]:
        """Recommendation and prediction validation accuracy (L3)."""
        return self._learning.validation_report(organization=organization)

    def calibration_report(
        self, *, organization: str = "default", strategy_class: str = "execution"
    ) -> dict[str, Any]:
        """Active calibration model and factor (L4)."""
        return self._learning.calibration_model(
            organization=organization, strategy_class=strategy_class
        )

    def wisdom_report(self, *, organization: str = "default") -> dict[str, Any]:
        """Active and retired lessons (L5)."""
        return self._learning.wisdom_report(organization=organization)

    def organization_report(self, *, organization: str = "default") -> dict[str, Any]:
        """Payload for ``venruk organization`` and GET /organization."""
        return self._learning.organization_payload(organization=organization)

    def readiness_report(self) -> dict[str, Any]:
        """Gen10 readiness report for program sign-off (L6)."""
        from venruk.product.learning.readiness import build_gen10_readiness_report

        return build_gen10_readiness_report(self._root)

    def list_wisdom(
        self, *, organization: str | None = None, status: str | None = None
    ) -> list[WisdomEntry]:
        return self._store.list_wisdom(organization=organization, status=status)

    def list_verdicts(
        self,
        *,
        organization: str | None = None,
        target_kind: str | None = None,
    ) -> list[ValidationVerdict]:
        return self._store.list_verdicts(
            organization=organization, target_kind=target_kind
        )

    def coverage(self) -> dict[str, Any]:
        """L1 coverage metrics for sign-off and dashboards."""
        outcomes = self._store.list_outcomes()
        seed_ids = self._store.seed_ingested_ids()
        sources = {o.source for o in outcomes}
        return {
            "outcome_count": len(outcomes),
            "seed_entries_ingested": len(seed_ids),
            "sources": sorted(sources),
            "organizations": sorted({o.organization for o in outcomes}),
            "memorized_count": sum(1 for o in outcomes if o.state == "memorized"),
            "pattern_count": len(self._store.list_patterns()),
            "run_count": len(self._store.list_runs()),
            "validation": self._store.validation_summary(),
            "calibration": (
                self._store.get_active_calibration("default").to_dict()
                if self._store.get_active_calibration("default")
                else None
            ),
            "wisdom": self._store.wisdom_summary(),
            "gen10_readiness": self.readiness_report(),
        }

    def ensure_consumer_registered(self) -> None:
        """Wire ``execution.outcome.recorded`` subscriber."""
        ensure_outcome_runtime(self._root)
        self._ensure_knowledge_bridge()

    def _ensure_knowledge_bridge(self) -> None:
        """Register P13 sync subscriber for ``learning.lesson.recorded``."""
        try:
            from venruk.product.knowledge import get_knowledge_service

            get_knowledge_service(project_root=self._root).register_sync_subscribers()
        except Exception:
            pass

    @property
    def repository(self) -> LearningRepository:
        return self._store

    @property
    def runtime(self) -> OutcomeRuntime:
        return self._runtime

    @property
    def learning_runtime(self) -> LearningRuntime:
        return self._learning


_service: OrganizationLearningService | None = None


def get_learning_service(
    *, project_root: Path | str | None = None
) -> OrganizationLearningService:
    global _service
    if _service is None or project_root is not None:
        _service = OrganizationLearningService(project_root=project_root)
    return _service


def reset_learning_service() -> None:
    global _service
    _service = None
