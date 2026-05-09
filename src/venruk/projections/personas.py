"""Persona routing — P0-4 entry points for Face surfaces."""
from __future__ import annotations

from enum import Enum

from venruk.contracts.scan_report.v1 import ReportProfile
from venruk.projections.models import ViewKind


class PersonaKind(str, Enum):
    PR = "pr"
    REPO = "repo"
    FLEET = "fleet"
    AUDIT = "audit"


PERSONA_VIEW: dict[PersonaKind, ViewKind] = {
    PersonaKind.PR: ViewKind.PULL_REQUEST,
    PersonaKind.REPO: ViewKind.REPOSITORY,
    PersonaKind.FLEET: ViewKind.FLEET,
    PersonaKind.AUDIT: ViewKind.COMPLIANCE,
}

PERSONA_PROFILE: dict[PersonaKind, ReportProfile] = {
    PersonaKind.PR: ReportProfile.DEVELOPER,
    PersonaKind.REPO: ReportProfile.DEVELOPER,
    PersonaKind.FLEET: ReportProfile.EXECUTIVE,
    PersonaKind.AUDIT: ReportProfile.COMPLIANCE,
}


def resolve_persona(persona: PersonaKind | str) -> tuple[ViewKind, ReportProfile]:
    target = persona if isinstance(persona, PersonaKind) else PersonaKind(str(persona).lower())
    return PERSONA_VIEW[target], PERSONA_PROFILE[target]
