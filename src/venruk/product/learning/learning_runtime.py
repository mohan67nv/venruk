"""Learning Runtime — session-scoped learning run over Gen3 LearningFabric (L2)."""
from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from venruk.intelligence.fleet_pattern_aggregator import get_fleet_pattern_aggregator
from venruk.learning.fabric import LearningFabric
from venruk.product.learning.memory_update import MemoryUpdateService
from venruk.product.learning.models import (
    DEFAULT_OUTCOME_WINDOW_DAYS,
    LearningRunSummary,
    OrganizationPattern,
    OutcomeRecord,
)
from venruk.product.learning.calibration import ConfidenceCalibrator
from venruk.product.learning.patterns import PatternDiscoveryService
from venruk.product.learning.prediction_validation import PredictionValidator
from venruk.product.learning.recommendation_validation import RecommendationValidator
from venruk.product.learning.store import LearningRepository
from venruk.product.learning.wisdom import WisdomService


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _run_id(organization: str, window_days: int) -> str:
    digest = hashlib.sha256(f"{organization}|{window_days}|learning_run".encode()).hexdigest()[:12]
    return f"lrn.{digest}"


class LearningRuntime:
    """Orchestrate a learning_run session: outcomes → fabric → patterns."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        store: LearningRepository | None = None,
        fabric: LearningFabric | None = None,
        memory: MemoryUpdateService | None = None,
        support_threshold: int | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store = store or LearningRepository(self._root)
        self._fabric = fabric or LearningFabric()
        self._memory = memory or MemoryUpdateService(self._root)
        from venruk.product.learning.models import DEFAULT_PATTERN_SUPPORT_THRESHOLD

        threshold = support_threshold if support_threshold is not None else DEFAULT_PATTERN_SUPPORT_THRESHOLD
        self._patterns = PatternDiscoveryService(
            self._fabric,
            fleet_aggregator=get_fleet_pattern_aggregator(self._root),
            support_threshold=threshold,
        )
        self._recommendation_validator = RecommendationValidator(self._fabric)
        self._prediction_validator = PredictionValidator()
        self._calibrator = ConfidenceCalibrator(self._root, store=self._store)
        self._wisdom = WisdomService(self._root, store=self._store, support_threshold=threshold)

    def run(
        self,
        *,
        organization: str = "default",
        window_days: int = DEFAULT_OUTCOME_WINDOW_DAYS,
        repository: str = "",
    ) -> LearningRunSummary:
        """Execute one learning run inside an Engineering Session."""
        outcomes = self._outcomes_in_window(organization, window_days)
        memory_before = self._memory.memory_count()
        run_id = _run_id(organization, window_days)

        existing = self._store.get_run(run_id)
        if existing is not None:
            return existing

        session_id = self._open_learning_session(organization, repository)
        synced = self._patterns.sync_outcomes_to_fabric(outcomes)
        discovered = self._patterns.discover(organization, outcomes)
        new_n, updated_n = self._persist_patterns(discovered)

        rec_val = self._recommendation_validator.validate_batch(
            outcomes, organization=organization
        )
        pred_val = self._prediction_validator.validate_batch(
            outcomes, organization=organization
        )
        self._persist_verdicts(rec_val.verdicts + pred_val.verdicts)

        cal_result = self._calibrator.fit(
            list(rec_val.verdicts) + list(pred_val.verdicts),
            organization=organization,
        )
        calibration_updates = 1 if cal_result.updated else 0

        wisdom_result = self._wisdom.distill(
            discovered, outcomes, organization=organization
        )

        for pattern in discovered:
            self._store.emit_event(
                "learning.pattern.discovered",
                {
                    "pattern_id": pattern.pattern_id,
                    "kind": pattern.kind,
                    "support_n": len(pattern.support_outcome_ids),
                    "confidence": pattern.confidence,
                },
            )

        memory_after = self._memory.memory_count()
        summary = LearningRunSummary(
            run_id=run_id,
            session_id=session_id,
            window_days=window_days,
            organization=organization,
            outcomes_processed=synced,
            patterns_new=new_n,
            patterns_updated=updated_n,
            validations_accepted=rec_val.accepted + pred_val.accepted,
            validations_rejected=rec_val.rejected + pred_val.rejected,
            validations_regressions=rec_val.regressions + pred_val.regressions,
            calibration_updates_n=calibration_updates,
            lessons_new=wisdom_result.new_n,
            lessons_retired=wisdom_result.retired_n,
            memory_growth=max(0, memory_after - memory_before),
        )
        self._store.append_run(summary)
        self._store.emit_event(
            "learning.run.completed",
            {
                "run_id": summary.run_id,
                "outcomes_n": summary.outcomes_processed,
                "patterns_new": summary.patterns_new,
                "lessons_new": summary.lessons_new,
            },
        )
        self._close_learning_session(session_id, summary)
        return summary

    def list_patterns(self, *, organization: str | None = None) -> list[OrganizationPattern]:
        return self._store.list_patterns(organization=organization)

    def latest_summary(self, *, organization: str | None = None) -> LearningRunSummary | None:
        runs = self._store.list_runs(organization=organization)
        return runs[-1] if runs else None

    def summary_payload(self, *, organization: str = "default") -> dict[str, Any]:
        """``venruk learn`` / GET /summary payload."""
        latest = self.latest_summary(organization=organization)
        patterns = self.list_patterns(organization=organization)
        outcomes = self._store.list_outcomes(organization=organization)
        fabric_summary = self._fabric.outcome_summary(organization)
        validation = self._store.validation_summary(organization=organization)
        calibration = self._store.get_active_calibration(organization)
        wisdom = self._store.list_wisdom(organization=organization, status="active")
        return {
            "organization": organization,
            "outcome_count": len(outcomes),
            "pattern_count": len(patterns),
            "lesson_count": len(wisdom),
            "latest_run": latest.to_dict() if latest else None,
            "fabric_adoption_rate": fabric_summary.adoption_rate,
            "validation": validation,
            "calibration": calibration.to_dict() if calibration else None,
            "wisdom": [w.to_dict() for w in wisdom[:10]],
            "patterns": [p.to_dict() for p in patterns[:10]],
        }

    def organization_payload(self, *, organization: str = "default") -> dict[str, Any]:
        """``venruk organization`` / GET /organization payload."""
        patterns = self.list_patterns(organization=organization)
        wisdom = self._store.list_wisdom(organization=organization, status="active")
        latest = self.latest_summary(organization=organization)
        validation = self._store.validation_summary(organization=organization)
        calibration = self._store.get_active_calibration(organization)

        def _top_patterns(kind: str | None = None) -> list[dict[str, Any]]:
            filtered = patterns
            if kind == "architecture":
                filtered = [p for p in patterns if p.kind == "recurring_decision"]
            elif kind == "security":
                filtered = [
                    p for p in patterns if "security" in p.statement.lower()
                ]
            elif kind == "delivery":
                filtered = [
                    p for p in patterns if p.kind in ("recurring_issue", "ci_failure")
                ]
            elif kind == "tech_debt":
                filtered = [
                    p for p in patterns if "debt" in p.statement.lower()
                ]
            ranked = sorted(
                filtered,
                key=lambda p: len(p.support_outcome_ids),
                reverse=True,
            )
            return [p.to_dict() for p in ranked[:5]]

        return {
            "organization": organization,
            "most_common_problems": _top_patterns(),
            "architecture_trends": _top_patterns("architecture"),
            "delivery_trends": _top_patterns("delivery"),
            "security_trends": _top_patterns("security"),
            "technical_debt_trends": _top_patterns("tech_debt"),
            "learning_progress": {
                "latest_run": latest.to_dict() if latest else None,
                "outcome_count": len(self._store.list_outcomes(organization=organization)),
                "pattern_count": len(patterns),
                "validation": validation,
                "calibration": calibration.to_dict() if calibration else None,
            },
            "engineering_wisdom": [w.to_dict() for w in wisdom],
            "wisdom_summary": self._store.wisdom_summary(organization=organization),
        }

    def wisdom_report(self, *, organization: str = "default") -> dict[str, Any]:
        """GET /wisdom payload."""
        entries = self._store.list_wisdom(organization=organization)
        return {
            "summary": self._store.wisdom_summary(organization=organization),
            "lessons": [e.to_dict() for e in entries],
        }

    def calibration_model(
        self, *, organization: str = "default", strategy_class: str = "execution"
    ) -> dict[str, Any]:
        """GET /calibration payload."""
        model = self._calibrator.active_model(organization, strategy_class)
        return {
            "active": model.to_dict() if model else None,
            "calibration_factor": self._calibrator.active_factor(
                organization, strategy_class=strategy_class
            ),
            "history_count": len(self._store.list_calibrations(organization=organization)),
        }

    def validation_report(self, *, organization: str | None = None) -> dict[str, Any]:
        """GET /validation payload."""
        verdicts = self._store.list_verdicts(organization=organization)
        return {
            "summary": self._store.validation_summary(organization=organization),
            "verdicts": [v.to_dict() for v in verdicts],
        }

    def _persist_verdicts(self, verdicts: tuple[Any, ...]) -> None:
        from venruk.product.learning.models import ValidationVerdict

        for verdict in verdicts:
            if not isinstance(verdict, ValidationVerdict):
                continue
            self._store.append_verdict(verdict)
            event_type = (
                "learning.recommendation.validated"
                if verdict.target_kind == "recommendation"
                else "learning.prediction.validated"
            )
            self._store.emit_event(
                event_type,
                {
                    "target_ref": verdict.target_ref,
                    "verdict": verdict.verdict,
                    "confidence_delta": round(
                        verdict.confidence_actual - verdict.confidence_predicted, 4
                    ),
                    "accuracy": verdict.accuracy,
                },
            )

    def _outcomes_in_window(
        self, organization: str, window_days: int
    ) -> list[OutcomeRecord]:
        cutoff = datetime.now(UTC) - timedelta(days=window_days)
        results: list[OutcomeRecord] = []
        for outcome in self._store.list_outcomes(organization=organization):
            try:
                recorded = datetime.fromisoformat(outcome.recorded_at.replace("Z", "+00:00"))
            except ValueError:
                results.append(outcome)
                continue
            if recorded >= cutoff:
                results.append(outcome)
            analyzed = outcome.with_state("analyzed")
            self._store.append_outcome(analyzed)
        return results

    def _persist_patterns(
        self, discovered: list[OrganizationPattern]
    ) -> tuple[int, int]:
        existing = {p.pattern_id: p for p in self._store.list_patterns()}
        new_n = 0
        updated_n = 0
        for pattern in discovered:
            prior = existing.get(pattern.pattern_id)
            if prior is None:
                new_n += 1
            else:
                updated_n += 1
            self._store.append_pattern(pattern)
        return new_n, updated_n

    def _open_learning_session(self, organization: str, repository: str) -> str:
        try:
            from venruk.product.execution import get_execution_service

            service = get_execution_service(project_root=self._root)
            session = service.open_session(
                repository=repository or self._root.name,
                organization=organization,
                trigger="learning_run",
            )
            return session.session_id
        except Exception:
            return f"lrn-session-{uuid.uuid4().hex[:12]}"

    def _close_learning_session(
        self, session_id: str, summary: LearningRunSummary
    ) -> None:
        if not session_id.startswith("lrn-session-"):
            try:
                from venruk.product.execution import get_execution_service

                service = get_execution_service(project_root=self._root)
                service.close_session(
                    session_id,
                    final_outcome="improvement",
                    patch_id=summary.run_id,
                    confidence_predicted=1.0,
                    confidence_actual=1.0,
                )
            except Exception:
                pass
