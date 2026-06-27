"""GitHub App JWT and installation token flow (Wave D)."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GitHubInstallation:
    installation_id: int
    account_login: str
    account_type: str
    repository_selection: str = "all"


@dataclass(frozen=True)
class GitHubAppToken:
    token: str
    expires_at: int
    installation_id: int


class GitHubAppAuth:
    """JWT + installation access token lifecycle via PyGithub."""

    def __init__(
        self,
        *,
        app_id: str | None = None,
        private_key_path: str | None = None,
        private_key: str | None = None,
    ) -> None:
        self._app_id = app_id or os.getenv("GITHUB_APP_ID", "")
        key_path = private_key_path or os.getenv("GITHUB_APP_PRIVATE_KEY_PATH", "")
        self._private_key = private_key or os.getenv("GITHUB_APP_PRIVATE_KEY", "")
        if not self._private_key and key_path:
            self._private_key = Path(key_path).read_text(encoding="utf-8")

    @property
    def configured(self) -> bool:
        return bool(self._app_id and self._private_key)

    def _integration(self):
        from github import Auth, GithubIntegration

        auth = Auth.AppAuth(self._app_id, self._private_key)
        return GithubIntegration(auth=auth)

    def create_installation_token(self, installation_id: int) -> GitHubAppToken:
        if not self.configured:
            raise ValueError("GitHub App credentials not configured")
        integration = self._integration()
        access = integration.get_access_token(installation_id)
        return GitHubAppToken(
            token=access.token,
            expires_at=int(getattr(access, "expires_at", time.time() + 3600)),
            installation_id=installation_id,
        )

    def list_installations(self) -> list[GitHubInstallation]:
        if not self.configured:
            return []
        integration = self._integration()
        installs = integration.get_installations()
        result: list[GitHubInstallation] = []
        for inst in installs:
            account = inst.raw_data.get("account", {})
            result.append(
                GitHubInstallation(
                    installation_id=inst.id,
                    account_login=account.get("login", ""),
                    account_type=account.get("type", ""),
                    repository_selection=inst.raw_data.get("repository_selection", "all"),
                )
            )
        return result

    def generate_manifest(self, *, name: str = "Venruk", url: str = "https://venruk.dev") -> dict[str, Any]:
        """GitHub App manifest for org installation."""
        return {
            "name": name,
            "url": url,
            "hook_attributes": {"url": f"{url.rstrip('/')}/api/github/webhook", "active": True},
            "redirect_url": f"{url.rstrip('/')}/api/github/callback",
            "setup_url": f"{url.rstrip('/')}/setup",
            "public": False,
            "default_permissions": {
                "checks": "write",
                "pull_requests": "write",
                "contents": "read",
                "metadata": "read",
            },
            "default_events": ["pull_request", "push", "installation", "installation_repositories"],
        }
