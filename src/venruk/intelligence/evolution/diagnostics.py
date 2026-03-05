"""
EvolutionDiagnostics — per-run diagnostics for EvolutionEngine.analyze().
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class EvolutionDiagnostics:
    """
    Per-run diagnostics for the EvolutionEngine.

    Records which dimensions were analyzed, which produced actionable
    trends, and any warnings encountered during analysis.
    """
    dimensions_analyzed: tuple[str, ...] = ()
    dimensions_with_trends: tuple[str, ...] = ()
    dimensions_skipped: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()

    @property
    def is_complete(self) -> bool:
        return len(self.errors) == 0

    @property
    def coverage(self) -> float:
        if not self.dimensions_analyzed:
            return 0.0
        return len(self.dimensions_with_trends) / len(self.dimensions_analyzed)
