"""Specialist protocol and base class."""
from __future__ import annotations

from typing import Protocol

from venruk.core.models import Finding, ScanContext
from venruk.specialists.models import (
    RecommendationEvidence,
    SpecialistMetadata,
    SpecialistRecommendation,
)


class SpecialistProtocol(Protocol):
    @property
    def metadata(self) -> SpecialistMetadata: ...

    def supports(self, finding: Finding, *, language: str | None = None) -> bool: ...

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None: ...


class BaseSpecialist:
    """Base class for deterministic specialists."""

    _metadata: SpecialistMetadata

    @property
    def metadata(self) -> SpecialistMetadata:
        return self._metadata

    def supports(self, finding: Finding, *, language: str | None = None) -> bool:
        if finding.category.value not in self._metadata.supported_finding_types:
            return False
        if self._metadata.supported_languages and language:
            if "*" not in self._metadata.supported_languages:
                if language not in self._metadata.supported_languages:
                    return False
        return True

    def analyze(
        self,
        finding: Finding,
        evidence: RecommendationEvidence,
        context: ScanContext | None = None,
    ) -> SpecialistRecommendation | None:
        raise NotImplementedError
