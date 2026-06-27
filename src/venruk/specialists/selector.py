"""Specialist selection — match findings to specialists."""
from __future__ import annotations

import os

from venruk.core.models import Finding
from venruk.specialists.base import SpecialistProtocol
from venruk.specialists.registry import SpecialistRegistry

_EXT_LANG = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".go": "go",
    ".java": "java",
    ".tf": "terraform",
}


class SpecialistSelector:
    """Select the best specialist(s) for a finding."""

    def __init__(self, registry: SpecialistRegistry) -> None:
        self._registry = registry

    def select(self, finding: Finding) -> list[SpecialistProtocol]:
        language = _EXT_LANG.get(
            os.path.splitext(finding.location.file_path)[1].lower()
        )
        matched: list[SpecialistProtocol] = []
        for specialist in self._registry.all_specialists():
            if specialist.supports(finding, language=language):
                matched.append(specialist)
        return matched
