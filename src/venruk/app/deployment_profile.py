"""
Deployment profile — progressive capability activation (ADR-003).

One platform, one codebase. Profiles gate which generation planes run at
orchestration time; they do not fork engines.
"""
from __future__ import annotations

from enum import Enum


class DeploymentProfile(str, Enum):
    """Runtime activation profile for Venruk (not a separate product)."""

    SOLO = "solo"
    TEAM = "team"
    ORGANIZATION = "organization"
    ENTERPRISE = "enterprise"

    @classmethod
    def from_string(cls, value: str) -> DeploymentProfile:
        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError(
            f"Unknown deployment profile '{value}'. "
            f"Valid: {', '.join(m.value for m in cls)}"
        )

    @property
    def enables_gen2(self) -> bool:
        return self in (
            DeploymentProfile.TEAM,
            DeploymentProfile.ORGANIZATION,
            DeploymentProfile.ENTERPRISE,
        )

    @property
    def enables_gen3(self) -> bool:
        return self in (
            DeploymentProfile.ORGANIZATION,
            DeploymentProfile.ENTERPRISE,
        )

    @property
    def enables_trust_full(self) -> bool:
        return self is DeploymentProfile.ENTERPRISE

    @property
    def requires_sso(self) -> bool:
        """Organization+ profiles require OIDC SSO when enforcement enabled (P4-S2)."""
        return self in (DeploymentProfile.ORGANIZATION, DeploymentProfile.ENTERPRISE)

    @property
    def label(self) -> str:
        return {
            DeploymentProfile.SOLO: "Solo Developer",
            DeploymentProfile.TEAM: "Team",
            DeploymentProfile.ORGANIZATION: "Organization",
            DeploymentProfile.ENTERPRISE: "Enterprise",
        }[self]
