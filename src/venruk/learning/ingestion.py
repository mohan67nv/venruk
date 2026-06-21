"""Unified learning outcome ingestion facade — MRP-08 / AR AS9."""
from __future__ import annotations

from typing import Any

from venruk.learning.engines import RecommendationOutcome
from venruk.platform.event_bus import OutcomeEventBus, get_outcome_event_bus
from venruk.platform.outcome_contracts import OutcomeEvent


class LearningIngestionService:
    """
    Single public path for recording Gen3 outcomes from composition bridges.

    Specialists, governance, and copilot adapters should route through here
    instead of calling ``LearningFabric.record_outcome`` directly.
    """

    def __init__(
        self,
        learning_fabric: Any,
        *,
        event_bus: OutcomeEventBus | None = None,
    ) -> None:
        self._fabric = learning_fabric
        self._bus = event_bus or get_outcome_event_bus()

    def ingest(self, event: OutcomeEvent) -> RecommendationOutcome | None:
        try:
            outcome = self._fabric.record_outcome(
                organization_id=event.organization_id,
                recommendation_id=event.recommendation_id,
                recommendation_title=event.recommendation_title,
                outcome_type=event.outcome_type,
                evidence=event.evidence,
            )
        except Exception:
            return None
        self._bus.publish(event)
        return outcome
