"""SSO session API routes — P4-S2 / MRP-13."""
from __future__ import annotations

import base64
import json
from typing import Any

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.oidc_flow import (
    build_authorize_url,
    new_oidc_state,
    oidc_stub_enabled,
    resolve_oidc_config,
    staging_stub_authorize_url,
)
from venruk.saas.persistence import TenantPersistence, default_persistence_path
from venruk.trust.identity import IdentityContext
from venruk.trust.jwt_auth import auth_mode
from venruk.trust.scopes import Scope
from venruk.trust.sso_policy import SSOEnforcementError


class SSOLogoutRequest(BaseModel):
    subject: str


class SSOCallbackRequest(BaseModel):
    tenant_id: str = "default"
    id_token: str | None = None
    code: str | None = None
    stub_subject: str | None = None


def _fake_jwt(*, sub: str, iss: str, aud: str) -> str:
    def _b64(payload: dict[str, str]) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
        return raw.rstrip("=")

    return f"{_b64({'alg': 'none'})}.{_b64({'sub': sub, 'iss': iss, 'aud': aud})}.sig"


_CP: SaaSControlPlane | None = None


def _control_plane() -> SaaSControlPlane:
    global _CP
    if _CP is None:
        path = default_persistence_path()
        persistence = TenantPersistence(path) if path else None
        _CP = SaaSControlPlane(persistence=persistence)
    return _CP


def _ensure_stub_tenant(cp: SaaSControlPlane, tenant_id: str, config: dict[str, str]) -> None:
    if cp.get(tenant_id) is not None:
        return
    cp.provision(tenant_id, tenant_id)
    cp.configure_sso(
        tenant_id,
        "oidc",
        {
            "issuer": config["issuer"],
            "audience": config["audience"],
        },
    )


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

    @app.get("/api/v1/auth/sso/authorize")
    def sso_authorize(
        request: Request,
        tenant_id: str = "default",
        redirect_uri: str | None = None,
    ) -> dict[str, Any]:
        cp = _control_plane()
        tenant = cp.get(tenant_id)
        config = resolve_oidc_config(tenant)
        state = new_oidc_state()
        app_origin = str(request.headers.get("origin") or request.base_url).rstrip("/")
        callback_uri = redirect_uri or config["redirect_uri"] or f"{app_origin}/login/callback"

        if oidc_stub_enabled() or not config["authorization_endpoint"] or not config["client_id"]:
            authorization_url = staging_stub_authorize_url(
                app_origin=app_origin,
                tenant_id=tenant_id,
                state=state,
            )
            mode = "stub"
        else:
            authorization_url = build_authorize_url(
                authorization_endpoint=config["authorization_endpoint"],
                client_id=config["client_id"],
                redirect_uri=callback_uri,
                state=state,
                scope=config["scope"],
            )
            mode = "oidc"

        return {
            "status": "ok",
            "mode": mode,
            "tenant_id": tenant_id,
            "state": state,
            "redirect_uri": callback_uri,
            "authorization_url": authorization_url,
        }

    @app.post("/api/v1/auth/sso/callback")
    def sso_callback(body: SSOCallbackRequest) -> dict[str, Any]:
        cp = _control_plane()
        config = resolve_oidc_config(cp.get(body.tenant_id))
        if oidc_stub_enabled():
            _ensure_stub_tenant(cp, body.tenant_id, config)

        if body.stub_subject and oidc_stub_enabled():
            subject = body.stub_subject.strip() or "developer@staging"
            id_token = _fake_jwt(
                sub=subject,
                iss=config["issuer"],
                aud=config["audience"],
            )
        elif body.id_token:
            id_token = body.id_token
            subject = body.stub_subject or ""
        else:
            raise HTTPException(400, "id_token or stub_subject required for SSO callback")

        try:
            session = cp.validate_oidc_login(
                body.tenant_id,
                id_token=id_token,
                subject=subject or "oidc-user",
                issuer=config["issuer"] or None,
            )
        except (PermissionError, ValueError) as exc:
            raise HTTPException(400, str(exc)) from exc

        return {
            "status": "ok",
            "subject": session.subject,
            "tenant_id": session.tenant_id,
            "provider": session.provider,
            "id_token": id_token,
            "authenticated_at": session.authenticated_at.isoformat(),
        }

    @app.post("/api/v1/auth/sso/logout")
    def sso_logout(
        body: SSOLogoutRequest,
        identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
    ) -> JSONResponse:
        subject = body.subject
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
