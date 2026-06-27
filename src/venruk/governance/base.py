"""Engineering policy protocol and base class."""
from __future__ import annotations

from typing import Protocol

from venruk.governance.models import PolicyEvaluationResult, PolicyMetadata
from venruk.specialists.models import SpecialistRecommendation


class EngineeringPolicy(Protocol):
    @property
    def metadata(self) -> PolicyMetadata: ...

    def supports(self, recommendation: SpecialistRecommendation) -> bool: ...

    def evaluate(self, recommendation: SpecialistRecommendation) -> PolicyEvaluationResult | None: ...


class BasePolicy:
    """Base class for deterministic engineering policies."""

    _metadata: PolicyMetadata

    @property
    def metadata(self) -> PolicyMetadata:
        return self._metadata

    def supports(self, recommendation: SpecialistRecommendation) -> bool:
        meta = self._metadata
        if meta.supported_specialists:
            if recommendation.specialist_source not in meta.supported_specialists:
                return False
        return True

    def evaluate(self, recommendation: SpecialistRecommendation) -> PolicyEvaluationResult | None:
        raise NotImplementedError
