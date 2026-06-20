"""GitHub PR copilot integration — PR_COMMENT renderer (GA-10)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.copilot.compose.renderers import render
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import OutputFormat
from venruk.integrations.github_auth import resolve_github_token
from venruk.integrations.http_client import HttpPublisherClient
from venruk.intelligence.context import IntelligenceContextProvider
from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
from venruk.store import StoreFactory


@dataclass
class PRCommentResult:
    body: str
    has_evidence: bool
    citations: tuple[str, ...]
    posted: bool = False
    post_error: str | None = None


class GitHubPRIntegration:
    """Generate and optionally post Venruk copilot PR review comments.

    Copilot publishes PR comments only — no GitHub Checks API. Canonical
    check-run publishing lives in ``workflow.publish.github.GitHubReviewPublisher``.
    """

    def __init__(
        self,
        project_root: str | Path = ".",
        *,
        client: HttpPublisherClient | None = None,
    ) -> None:
        self._root = Path(project_root)
        self._http = client or HttpPublisherClient()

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
        owner: str,
        repo: str,
        pr_number: int,
        body: str,
        *,
        token: str | None = None,
    ) -> PRCommentResult:
        """Post PR comment via shared HTTP client — comments only, no Checks API."""
        api_token = resolve_github_token(token)
        if not api_token:
            return PRCommentResult(
                body=body,
                has_evidence=True,
                citations=(),
                posted=False,
                post_error="GITHUB_TOKEN not set",
            )
        url = f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments"
        resp = self._http.request(
            "POST",
            url,
            headers={
                "Authorization": f"Bearer {api_token}",
                "Accept": "application/vnd.github+json",
            },
            json_body={"body": body},
        )
        if resp.ok:
            return PRCommentResult(body=body, has_evidence=True, citations=(), posted=True)
        return PRCommentResult(
            body=body,
            has_evidence=True,
            citations=(),
            posted=False,
            post_error=resp.error or f"HTTP {resp.status_code}",
        )

    def review_pr(
        self,
        findings_summary: str,
        *,
        owner: str = "",
        repo: str = "",
        pr_number: int = 0,
        post: bool = False,
    ) -> PRCommentResult:
        query = (
            "Review this pull request based on stored engineering intelligence. "
            f"Findings summary:\n{findings_summary}"
        )
        result = self.generate_comment(query)
        if post and owner and repo and pr_number:
            posted = self.post_comment(owner, repo, pr_number, result.body)
            result = PRCommentResult(
                body=posted.body,
                has_evidence=result.has_evidence,
                citations=result.citations,
                posted=posted.posted,
                post_error=posted.post_error,
            )
        return result
