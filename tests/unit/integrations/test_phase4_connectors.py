"""Jira connector and SSO pilot tests."""
from __future__ import annotations

import base64
import json

import pytest

from venruk.integrations.jira import JiraConnector, jira_ticket_executor
from venruk.saas.control_plane import SaaSControlPlane


def _fake_jwt(*, sub: str, iss: str, aud: str) -> str:
    def _b64(payload: dict[str, str]) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
        return raw.rstrip("=")

    return f"{_b64({'alg': 'none'})}.{_b64({'sub': sub, 'iss': iss, 'aud': aud})}.sig"


def test_jira_dry_run_without_credentials():
    ticket = JiraConnector().create_issue("Test summary", "Test body")
    assert ticket.status == "dry_run"
    assert ticket.key.startswith("DRY-")


def test_jira_ticket_executor():
    from venruk.autonomous.engine import ProposedAction

    action = ProposedAction(
        action_id="a1",
        action_type="jira_ticket",
        description="Fix policy violation",
        evidence_refs=("scan-1",),
    )
    outcome = jira_ticket_executor(action)
    assert "jira_key" in outcome
    assert outcome["dry_run"] is True


class TestSSOPilot:
    def test_oidc_login_after_configure(self):
        cp = SaaSControlPlane()
        cp.provision("acme", "Acme Corp")
        cp.configure_sso(
            "acme",
            "oidc",
            {"issuer": "https://idp.example.com", "audience": "venruk-api", "client_id": "venruk"},
        )
        token = _fake_jwt(
            sub="user@acme.com",
            iss="https://idp.example.com",
            aud="venruk-api",
        )
        session = cp.validate_oidc_login(
            "acme",
            id_token=token,
            subject="user@acme.com",
            issuer="https://idp.example.com",
        )
        assert session.tenant_id == "acme"
        assert cp.get_sso_session("user@acme.com") is not None

    def test_oidc_rejects_unconfigured_tenant(self):
        cp = SaaSControlPlane()
        cp.provision("beta", "Beta Inc")
        with pytest.raises(PermissionError):
            cp.validate_oidc_login("beta", id_token="token1234567890", subject="u@beta.com")
