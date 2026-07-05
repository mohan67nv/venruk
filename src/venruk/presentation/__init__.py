"""Part 06 — Presentation Platform (Sprint 5)."""
from venruk.presentation.coordinator import (
    PresentationCoordinator,
    get_presentation_coordinator,
    reset_presentation_coordinator,
)
from venruk.presentation.result import PresentationRenderResult

__all__ = [
    "PresentationCoordinator",
    "PresentationRenderResult",
    "get_presentation_coordinator",
    "reset_presentation_coordinator",
]
