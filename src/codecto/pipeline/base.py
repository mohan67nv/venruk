"""
PipelineStage protocol — the contract every pipeline stage must satisfy.

A stage receives a PipelineContext, enriches or transforms it, and returns
the (possibly mutated) context for the next stage.  Returning the context
explicitly makes data flow visible and keeps stages unit-testable in isolation.

Design rules:
  - Stages must NOT import from each other.
  - Stages must NOT access global mutable state directly (use context).
  - Stages should log using get_logger(__name__), not print().
  - Raising an exception aborts the pipeline; catch and record in
    context.errors for recoverable failures.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from codecto.pipeline.context import PipelineContext


@runtime_checkable
class PipelineStage(Protocol):
    """
    Structural protocol for pipeline stages.

    Any class that has a ``name`` property and a ``run`` method
    satisfies this protocol without inheriting from it.
    """

    @property
    def name(self) -> str:
        """Unique human-readable stage identifier used in logging and timings."""
        ...

    def run(self, context: "PipelineContext") -> "PipelineContext":
        """
        Execute this stage.

        Args:
            context: Shared pipeline state.  Stages may mutate fields that
                     are designated as their responsibility (see PipelineContext
                     field comments for ownership rules).

        Returns:
            The same context object, after enrichment.  Returning it
            explicitly keeps the intent clear and simplifies testing.
        """
        ...
