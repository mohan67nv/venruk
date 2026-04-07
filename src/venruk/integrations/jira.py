"""Jira outcomes connector — Gen5 action executor (Phase 4)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class JiraTicket:
    key: str
    summary: str
    url: str
    status: str = "created"


class JiraConnector:
    """Create Jira issues from approved autonomous actions."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        email: str | None = None,
        api_token: str | None = None,
        project_key: str | None = None,
    ) -> None:
        self._base_url = (base_url or os.getenv("JIRA_BASE_URL", "")).rstrip("/")
        self._email = email or os.getenv("JIRA_EMAIL", "")
        self._api_token = api_token or os.getenv("JIRA_API_TOKEN", "")
        self._project_key = project_key or os.getenv("JIRA_PROJECT_KEY", "ENG")

    @property
    def configured(self) -> bool:
        return bool(self._base_url and self._email and self._api_token)

    def create_issue(self, summary: str, description: str, *, issue_type: str = "Task") -> JiraTicket:
        if not self.configured:
            key = f"DRY-{abs(hash(summary)) % 10000:04d}"
            return JiraTicket(
                key=key,
                summary=summary,
                url=f"{self._base_url or 'https://jira.example.com'}/browse/{key}",
                status="dry_run",
            )

        import base64
        import json
        import urllib.request

        auth = base64.b64encode(f"{self._email}:{self._api_token}".encode()).decode()
        payload = {
            "fields": {
                "project": {"key": self._project_key},
                "summary": summary[:255],
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": description[:32000]}],
                        }
                    ],
                },
                "issuetype": {"name": issue_type},
            }
        }
        url = f"{self._base_url}/rest/api/3/issue"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Basic {auth}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
        key = data.get("key", "UNKNOWN")
        return JiraTicket(
            key=key,
            summary=summary,
            url=f"{self._base_url}/browse/{key}",
            status="created",
        )


def jira_ticket_executor(action) -> dict[str, Any]:
    """Default AutonomousEngine executor for jira_ticket actions."""
    connector = JiraConnector()
    ticket = connector.create_issue(
        summary=action.description[:255],
        description=(
            f"Autonomous action {action.action_id}\n"
            f"Evidence: {', '.join(action.evidence_refs) or 'none'}"
        ),
    )
        return {
            "jira_key": ticket.key,
            "jira_url": ticket.url,
            "status": ticket.status,
            "dry_run": not connector.configured,
        }


def sync_outcome_status(issue_key: str, outcome_status: str) -> dict[str, Any]:
    """Stub: sync ADOPTED/IGNORED outcome status to Jira (W-E4)."""
    connector = JiraConnector()
    return {
        "issue_key": issue_key,
        "outcome_status": outcome_status,
        "synced": connector.configured,
        "dry_run": not connector.configured,
    }
