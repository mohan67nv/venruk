"""Face workspace mode registry — ten static sidebar modes (S1)."""
from __future__ import annotations

from dataclasses import dataclass

from venruk.projections.models import ViewKind


@dataclass(frozen=True)
class FaceModeRegistration:
    mode_id: str
    label: str
    view_kind: ViewKind
    default_profile: str
    default_density: str
    order: int = 0

    def to_tab_dict(self) -> dict[str, str | int]:
        return {
            "id": self.mode_id,
            "label": self.label,
            "view_kind": self.view_kind.value,
            "default_profile": self.default_profile,
            "default_density": self.default_density,
            "order": self.order,
        }


FACE_MODES: tuple[FaceModeRegistration, ...] = (
    FaceModeRegistration("engineering", "Engineering", ViewKind.ENGINEERING, "developer", "standard", 0),
    FaceModeRegistration("executive", "Executive", ViewKind.EXECUTIVE, "executive", "summary", 1),
    FaceModeRegistration("security", "Security", ViewKind.SECURITY, "developer", "standard", 2),
    FaceModeRegistration("platform", "Platform", ViewKind.PLATFORM, "lead", "standard", 3),
    FaceModeRegistration("fleet", "Fleet", ViewKind.FLEET, "lead", "standard", 4),
    FaceModeRegistration("repository", "Repository", ViewKind.REPOSITORY, "developer", "standard", 5),
    FaceModeRegistration("compliance", "Compliance", ViewKind.COMPLIANCE, "compliance", "standard", 6),
    FaceModeRegistration("workflow", "Workflow", ViewKind.WORKFLOW, "lead", "standard", 7),
    FaceModeRegistration("trends", "Trends", ViewKind.TRENDS, "lead", "standard", 8),
    FaceModeRegistration("benchmarks", "Benchmarks", ViewKind.BENCHMARKS, "developer", "standard", 9),
)


def list_face_modes() -> tuple[FaceModeRegistration, ...]:
    # TODO Foundation: filter available_modes from UserContext.available_modes
    # after auth scopes are implemented. Currently returns all modes.
    return FACE_MODES


def get_face_mode(mode_id: str) -> FaceModeRegistration | None:
    for mode in FACE_MODES:
        if mode.mode_id == mode_id:
            return mode
    return None


def default_face_mode() -> FaceModeRegistration:
    return FACE_MODES[0]
