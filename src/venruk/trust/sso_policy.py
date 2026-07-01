"""SSO enforcement policy — P4-S2 / MRP-13 Organization+ production profile."""
from __future__ import annotations

import os

from venruk.app.deployment_profile import DeploymentProfile


class SSOEnforcementError(Exception):
    """SSO required but not configured or session invalid."""


def sso_enforcement_enabled() -> bool:
    return os.environ.get("VENRUK_SSO_ENFORCE", "").lower() in ("1", "true", "yes")


def profile_requires_sso(profile: str | DeploymentProfile) -> bool:
    """Organization+ deployments require OIDC SSO in production."""
    if isinstance(profile, str):
        profile = DeploymentProfile.from_string(profile)
    return profile in (DeploymentProfile.ORGANIZATION, DeploymentProfile.ENTERPRISE)


def assert_sso_configured(*, tenant_sso_configured: bool, profile: str | DeploymentProfile) -> None:
    """Raise when Organization+ profile lacks SSO configuration."""
    if not profile_requires_sso(profile):
        return
    if not sso_enforcement_enabled():
        return
    if not tenant_sso_configured:
        raise SSOEnforcementError("OIDC SSO must be configured for Organization+ profile")


def assert_active_sso_session(*, subject: str, session_subject: str | None, tenant_id: str, session_tenant: str | None) -> None:
    """Validate SSO session binding for logout-sensitive routes."""
    if session_subject is None:
        raise SSOEnforcementError("No active SSO session")
    if session_subject != subject:
        raise SSOEnforcementError("SSO session subject mismatch")
    if session_tenant and session_tenant != tenant_id:
        raise SSOEnforcementError("SSO session tenant mismatch")
