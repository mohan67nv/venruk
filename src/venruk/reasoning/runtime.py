"""ENG-0213 — Reasoning Runtime — strategy + engine orchestration (Sprint 3)."""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from venruk.reasoning.comparative_decision import DecisionIntelligenceEngine
from venruk.reasoning.decision_intelligence import DecisionIntelligenceEngineV2
from venruk.reasoning.governance import ReasoningGovernance
from venruk.reasoning.observability import ReasoningObservability, ReasoningTrace
from venruk.reasoning.prediction_engine import PredictionEngine
from venruk.reasoning.reasoning_graph import build_reasoning_graph
from venruk.reasoning.recommendation_engine import RecommendationEngine
from venruk.reasoning.result import ReasoningResult
from venruk.reasoning.scenario_engine import ScenarioEngine
from venruk.reasoning.strategy_registry import ReasoningStrategy, ReasoningStrategyRegistry

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace


class ReasoningRuntime:
    """
    Orchestrates strategy selection, engine execution, governance, and observability.

    Called by ReasoningCoordinator — not directly by Face consumers.
    """

    ENG_ID = "ENG-0213"

    def __init__(
        self,
        *,
        strategy_registry: ReasoningStrategyRegistry | None = None,
        observability: ReasoningObservability | None = None,
    ) -> None:
        from venruk.reasoning.observability import get_reasoning_observability
        from venruk.reasoning.strategy_registry import get_reasoning_strategy_registry

        self._strategies = strategy_registry or get_reasoning_strategy_registry()
        self._observability = observability or get_reasoning_observability()
        self._comparative = DecisionIntelligenceEngine()
        self._roi = DecisionIntelligenceEngineV2()
        self._prediction = PredictionEngine()
        self._scenario = ScenarioEngine()
        self._recommendations = RecommendationEngine()
        self._governance = ReasoningGovernance()

    def execute(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle | None = None,
        *,
        strategy: str | None = None,
    ) -> ReasoningResult:
        selected = self._strategies.resolve(strategy)
        trace = self._observability.start_trace(selected.strategy_id)
        governance = self._governance.evaluate(workspace)

        comparative: tuple[Any, ...] = ()
        scored: tuple[Any, ...] = ()
        predictions: tuple[Any, ...] = ()
        scenarios: tuple[Any, ...] = ()
        recommendations: tuple[dict[str, Any], ...] = ()

        engines = set(selected.engines)
        if "comparative" in engines:
            trace.engines_run.append("comparative")
            comparative = self._comparative.evaluate(workspace, limit=5)
            trace.comparative_count = len(comparative)

        if "roi_queue" in engines:
            trace.engines_run.append("roi_queue")
            rec_dicts = [
                {
                    "finding_id": str(getattr(r, "finding_id", "") or ""),
                    "title": str(getattr(r, "title", "") or getattr(r, "action", "")),
                    "severity": str(getattr(getattr(r, "severity", None), "value", getattr(r, "severity", "medium"))),
                    "effort_band": str(getattr(r, "effort_band", "m")),
                }
                for r in getattr(workspace, "recommendations", [])[:12]
            ]
            scored = tuple(self._roi.rank_with_roi(rec_dicts))
            trace.scored_count = len(scored)

        if "forecast" in engines:
            trace.engines_run.append("forecast")
            predictions = tuple(asyncio.run(self._prediction.forecast(workspace)))
            trace.prediction_count = len(predictions)

        if "scenario" in engines:
            trace.engines_run.append("scenario")
            scenarios = self._scenario.simulate(workspace, intelligence)
            trace.scenario_count = len(scenarios)

        if "recommendations" in engines:
            trace.engines_run.append("recommendations")
            recommendations = tuple(self._recommendations.list_action_items(workspace))

        # Graph context from intelligence bundle — no direct intelligence imports (ENG-0205)
        if intelligence is not None:
            build_reasoning_graph(
                workspace,
                graph_data=intelligence.knowledge_graph,
            )

        trace.governance_passed = governance.passed
        self._observability.complete_trace(trace)

        return ReasoningResult(
            trace_id=trace.trace_id,
            strategy_id=selected.strategy_id,
            comparative_decisions=comparative,
            scored_decisions=scored,
            predictions=predictions,
            scenarios=scenarios,
            recommendations=recommendations,
            governance_passed=governance.passed,
            governance_notes=governance.notes,
        )

    def list_strategies(self) -> list[ReasoningStrategy]:
        return self._strategies.list_strategies()

    def last_trace(self) -> ReasoningTrace | None:
        return self._observability.last_trace()
