"""GitHub App installation lifecycle (Wave D)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.integrations.github_app.auth import GitHubAppAuth, GitHubInstallation


@dataclass
class InstallationRecord:
    installation_id: int
    account_login: str
    status: str
    installed_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    suspended_at: datetime | None = None


class GitHubInstallationRegistry:
    """In-memory installation lifecycle tracker."""

    def __init__(self) -> None:
        self._records: dict[int, InstallationRecord] = {}

    def sync_from_github(self, auth: GitHubAppAuth | None = None) -> list[InstallationRecord]:
        app_auth = auth or GitHubAppAuth()
        records: list[InstallationRecord] = []
        for inst in app_auth.list_installations():
            rec = InstallationRecord(
                installation_id=inst.installation_id,
                account_login=inst.account_login,
                status="active",
            )
            self._records[inst.installation_id] = rec
            records.append(rec)
        return records

    def handle_webhook(self, payload: dict[str, Any]) -> InstallationRecord | None:
        action = payload.get("action", "")
        installation = payload.get("installation", {})
        inst_id = installation.get("id")
        if not inst_id:
            return None
        account = installation.get("account", {})
        login = account.get("login", "")
        if action in ("created", "added"):
            rec = InstallationRecord(installation_id=inst_id, account_login=login, status="active")
            self._records[inst_id] = rec
            return rec
        if action in ("deleted", "removed"):
            rec = self._records.get(inst_id) or InstallationRecord(
                installation_id=inst_id, account_login=login, status="removed"
            )
            rec = InstallationRecord(
                installation_id=inst_id,
                account_login=login,
                status="removed",
                suspended_at=datetime.now(UTC),
            )
            self._records[inst_id] = rec
            return rec
        if action == "suspend":
            rec = InstallationRecord(
                installation_id=inst_id,
                account_login=login,
                status="suspended",
                suspended_at=datetime.now(UTC),
            )
            self._records[inst_id] = rec
            return rec
        return self._records.get(inst_id)

    def get(self, installation_id: int) -> InstallationRecord | None:
        return self._records.get(installation_id)

    def list_active(self) -> list[InstallationRecord]:
        return [r for r in self._records.values() if r.status == "active"]
