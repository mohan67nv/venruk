"""Finding export to workflow systems — ES12 / ENT-MJ-6 (Jira + Linear MVP)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.integrations.jira import JiraConnector


@dataclass(frozen=True)
class FindingExportResult:
    provider: str
    external_id: str
    url: str
    status: str
    dry_run: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "external_id": self.external_id,
            "url": self.url,
            "status": self.status,
            "dry_run": self.dry_run,
        }


def export_finding_to_jira(
    *,
    title: str,
    description: str,
    severity: str = "medium",
    connector: JiraConnector | None = None,
) -> FindingExportResult:
    """Create Jira issue from a governed finding (webhook/export MVP)."""
    jira = connector or JiraConnector()
    issue_type = "Bug" if severity.lower() in ("critical", "high") else "Task"
    ticket = jira.create_issue(
        summary=f"[Venruk] {title}"[:255],
        description=description,
        issue_type=issue_type,
    )
    return FindingExportResult(
        provider="jira",
        external_id=ticket.key,
        url=ticket.url,
        status=ticket.status,
        dry_run=not jira.configured,
    )


def export_finding_to_linear(
    *,
    title: str,
    description: str,
    team_id: str = "ENG",
) -> FindingExportResult:
    """Dry-run Linear export until OAuth app creds configured (MVP stub)."""
    external_id = f"LIN-{abs(hash(title)) % 100000:05d}"
    return FindingExportResult(
        provider="linear",
        external_id=external_id,
        url=f"https://linear.app/team/{team_id}/issue/{external_id}",
        status="dry_run",
        dry_run=True,
    )
