"""OIDC authorization URL helpers — P-02 staging redirect flow."""
from __future__ import annotations

import os
import secrets
from typing import Any
from urllib.parse import urlencode

from venruk.saas.models import Tenant


def oidc_stub_enabled() -> bool:
    """When true, authorize returns a local stub callback instead of a real IdP."""
    return os.environ.get("VENRUK_OIDC_STUB", "1").lower() in ("1", "true", "yes")


def resolve_oidc_config(tenant: Tenant | None) -> dict[str, str]:
    sso: dict[str, Any] = {}
    if tenant is not None:
        raw = tenant.metadata.get("sso", {})
        if isinstance(raw, dict):
            sso = raw
    return {
        "authorization_endpoint": os.environ.get("VENRUK_OIDC_AUTHORIZATION_ENDPOINT", "")
        or str(sso.get("authorization_endpoint", "")),
        "client_id": os.environ.get("VENRUK_OIDC_CLIENT_ID", "") or str(sso.get("client_id", "")),
        "redirect_uri": os.environ.get("VENRUK_OIDC_REDIRECT_URI", "") or str(sso.get("redirect_uri", "")),
        "issuer": str(sso.get("issuer", os.environ.get("VENRUK_OIDC_ISSUER", "https://idp.staging.venruk"))),
        "audience": str(sso.get("audience", os.environ.get("VENRUK_OIDC_AUDIENCE", "venruk-api"))),
        "scope": str(sso.get("scope", "openid profile email")),
    }


def new_oidc_state() -> str:
    return secrets.token_urlsafe(24)


def build_authorize_url(
    *,
    authorization_endpoint: str,
    client_id: str,
    redirect_uri: str,
    state: str,
    scope: str = "openid profile email",
    response_type: str = "code",
) -> str:
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": response_type,
        "scope": scope,
        "state": state,
    }
    return f"{authorization_endpoint}?{urlencode(params)}"


def staging_stub_authorize_url(*, app_origin: str, tenant_id: str, state: str) -> str:
    """Local stub — redirects to dashboard callback without a real IdP."""
    params = urlencode({"stub": "1", "tenant_id": tenant_id, "state": state})
    return f"{app_origin.rstrip('/')}/login/callback?{params}"
