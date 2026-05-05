"""GitLab MR copilot integration — PR_COMMENT renderer (GA-10)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.copilot.compose.renderers import render
from venruk.copilot.integrations.github import PRCommentResult
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import OutputFormat
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.store import StoreFactory


class GitLabMRIntegration:
    """Generate and optionally post Venruk copilot merge request comments."""

    def __init__(self, project_root: str | Path = ".") -> None:
        self._root = Path(project_root)

    def generate_comment(self, query: str, *, session_id: str | None = None) -> PRCommentResult:
        store = StoreFactory.resolve(self._root)
        load = IntelligenceContextProvider(store).load_latest()
        platform_result = None
        if load.ok and load.context is not None:
            platform_result = EngineeringIntelligencePlatform(context=load.context).analyze()

        kernel = CopilotKernel()
        sid = session_id or kernel.start_session(project_root=str(self._root))
        response = kernel.ask(
            query,
            platform_result,
            session_id=sid,
            output_format=OutputFormat.PR_COMMENT,
        )
        if session_id is None:
            kernel.end_session(sid)

        body = render(response, OutputFormat.PR_COMMENT)
        if not isinstance(body, str):
            body = str(body)
        return PRCommentResult(
            body=body,
            has_evidence=response.has_evidence,
            citations=response.citation_labels,
        )

    def post_comment(
        self,
        project_id: str,
        mr_iid: int,
        body: str,
        *,
        token: str | None = None,
        gitlab_url: str = "https://gitlab.com",
    ) -> PRCommentResult:
        api_token = token or os.getenv("GITLAB_TOKEN", "")
        if not api_token:
            return PRCommentResult(
                body=body,
                has_evidence=True,
                citations=(),
                posted=False,
                post_error="GITLAB_TOKEN not set",
            )
        try:
            import urllib.request

            encoded = __import__("urllib.parse").quote(project_id, safe="")
            url = f"{gitlab_url.rstrip('/')}/api/v4/projects/{encoded}/merge_requests/{mr_iid}/notes"
            payload = __import__("json").dumps({"body": body}).encode()
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "PRIVATE-TOKEN": api_token,
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
            return PRCommentResult(body=body, has_evidence=True, citations=(), posted=True)
        except Exception as exc:
            return PRCommentResult(
                body=body,
                has_evidence=True,
                citations=(),
                posted=False,
                post_error=str(exc),
            )
