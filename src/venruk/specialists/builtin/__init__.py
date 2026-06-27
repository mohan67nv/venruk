"""Register built-in specialists — Sprint P5-3."""
from __future__ import annotations

from venruk.specialists.builtin.architecture import ArchitectureSpecialist
from venruk.specialists.builtin.dependencies import DependenciesSpecialist
from venruk.specialists.builtin.documentation import DocumentationSpecialist
from venruk.specialists.builtin.iac import IaCSpecialist
from venruk.specialists.builtin.performance import PerformanceSpecialist
from venruk.specialists.builtin.security import SecuritySpecialist
from venruk.specialists.builtin.testing import TestingSpecialist
from venruk.specialists.registry import SpecialistRegistry


def load_builtin_specialists(registry: SpecialistRegistry) -> None:
    if registry.count > 0:
        return
    for specialist in (
        SecuritySpecialist(),
        DependenciesSpecialist(),
        DocumentationSpecialist(),
        TestingSpecialist(),
        ArchitectureSpecialist(),
        PerformanceSpecialist(),
        IaCSpecialist(),
    ):
        registry.register(specialist)
