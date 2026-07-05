"""ENG-0202 — Reasoning Strategy Registry (Sprint 3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

StrategyKind = Literal["default", "comparative", "roi_queue", "forecast", "scenario", "full"]


@dataclass(frozen=True)
class ReasoningStrategy:
    strategy_id: str
    name: str
    kind: StrategyKind
    version: str
    engines: tuple[str, ...]
    description: str = ""

    def to_dict(self) -> dict[str, str | list[str]]:
        return {
            "strategy_id": self.strategy_id,
            "name": self.name,
            "kind": self.kind,
            "version": self.version,
            "engines": list(self.engines),
            "description": self.description,
        }


_BUILTIN: tuple[ReasoningStrategy, ...] = (
    ReasoningStrategy(
        strategy_id="reasoning.default/1.0",
        name="Default Face Reasoning",
        kind="default",
        version="1.0",
        engines=("comparative", "roi_queue", "forecast"),
        description="Comparative decisions + ROI queue + forecasts for Face pipeline.",
    ),
    ReasoningStrategy(
        strategy_id="reasoning.full/1.0",
        name="Full Reasoning",
        kind="full",
        version="1.0",
        engines=("comparative", "roi_queue", "forecast", "scenario", "recommendations"),
        description="All finding-level reasoning engines including what-if scenarios.",
    ),
    ReasoningStrategy(
        strategy_id="reasoning.comparative/1.0",
        name="Comparative Decisions",
        kind="comparative",
        version="1.0",
        engines=("comparative",),
    ),
    ReasoningStrategy(
        strategy_id="reasoning.roi_queue/1.0",
        name="ROI Decision Queue",
        kind="roi_queue",
        version="1.0",
        engines=("roi_queue",),
    ),
    ReasoningStrategy(
        strategy_id="reasoning.forecast/1.0",
        name="Risk Forecast",
        kind="forecast",
        version="1.0",
        engines=("forecast",),
    ),
    ReasoningStrategy(
        strategy_id="reasoning.scenario/1.0",
        name="What-If Scenarios",
        kind="scenario",
        version="1.0",
        engines=("scenario",),
    ),
)


class ReasoningStrategyRegistry:
    """Register, version, and select reasoning strategies."""

    def __init__(self) -> None:
        self._strategies: dict[str, ReasoningStrategy] = {
            s.strategy_id: s for s in _BUILTIN
        }

    def register(self, strategy: ReasoningStrategy) -> None:
        self._strategies[strategy.strategy_id] = strategy

    def get(self, strategy_id: str) -> ReasoningStrategy:
        if strategy_id not in self._strategies:
            raise KeyError(f"Unknown reasoning strategy: {strategy_id}")
        return self._strategies[strategy_id]

    def resolve(self, strategy: str | None = None) -> ReasoningStrategy:
        if strategy is None or strategy in {"default", "reasoning.default/1.0"}:
            return self.get("reasoning.default/1.0")
        if strategy in self._strategies:
            return self.get(strategy)
        for s in self._strategies.values():
            if s.kind == strategy:  # type: ignore[comparison-overlap]
                return s
        raise KeyError(f"Unknown reasoning strategy selector: {strategy}")

    def list_strategies(self) -> list[ReasoningStrategy]:
        return list(self._strategies.values())


_registry: ReasoningStrategyRegistry | None = None


def get_reasoning_strategy_registry() -> ReasoningStrategyRegistry:
    global _registry
    if _registry is None:
        _registry = ReasoningStrategyRegistry()
    return _registry


def reset_reasoning_strategy_registry() -> None:
    global _registry
    _registry = None
