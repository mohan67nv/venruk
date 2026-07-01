"""SSO session API routes — P4-S2 / MRP-13."""
from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException
from fastapi.responses import JSONResponse

from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.persistence import TenantPersistence, default_persistence_path
from venruk.trust.identity import IdentityContext
from venruk.trust.jwt_auth import auth_mode
from venruk.trust.scopes import Scope
from venruk.trust.sso_policy import SSOEnforcementError


def _control_plane() -> SaaSControlPlane:
    path = default_persistence_path()
    persistence = TenantPersistence(path) if path else None
    return SaaSControlPlane(persistence=persistence)


def register_sso_routes(app, *, require_scope) -> None:
    """Mount SSO logout/session routes on FastAPI app."""

    @app.get("/api/v1/auth/sso/session")
    def sso_session(
        subject: str,
        identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
    ) -> dict[str, Any]:
        if identity.subject_id != subject and auth_mode() == "production":
            raise HTTPException(403, "Cannot read another subject's SSO session")
        cp = _control_plane()
        session = cp.get_sso_session(subject)
        if session is None:
            raise HTTPException(404, "SSO session not found")
        return {
            "status": "ok",
            "subject": session.subject,
            "tenant_id": session.tenant_id,
            "provider": session.provider,
            "authenticated_at": session.authenticated_at.isoformat(),
        }

    @app.post("/api/v1/auth/sso/logout")
    def sso_logout(
        subject: str,
        identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
    ) -> JSONResponse:
        if identity.subject_id != subject and auth_mode() == "production":
            raise HTTPException(403, "Cannot logout another subject")
        cp = _control_plane()
        if not cp.logout_sso(subject):
            raise HTTPException(404, "SSO session not found")
        return JSONResponse({"status": "ok", "logged_out": subject})

    @app.get("/api/v1/auth/sso/enforcement")
    def sso_enforcement_status(profile: str = "organization") -> dict[str, Any]:
        cp = _control_plane()
        try:
            cp.assert_sso_ready_for_profile(profile)
            ready = True
            detail = "SSO enforcement satisfied"
        except SSOEnforcementError as exc:
            ready = False
            detail = str(exc)
        return {
            "profile": profile,
            "enforcement_enabled": __import__("os").environ.get("VENRUK_SSO_ENFORCE", ""),
            "ready": ready,
            "detail": detail,
        }
