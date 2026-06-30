"""Sourcegraph connector — integrate, don't rebuild index (Wave D)."""
from __future__ import annotations

import os
from typing import Any

from venruk.integrations.http_client import HttpPublisherClient


class SourcegraphConnector:
    """Query Sourcegraph search API for symbol hits."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        token: str | None = None,
    ) -> None:
        self._base_url = (base_url or os.getenv("SOURCEGRAPH_URL", "")).rstrip("/")
        self._token = token or os.getenv("SOURCEGRAPH_TOKEN", "")
        self._client = HttpPublisherClient()

    @property
    def configured(self) -> bool:
        return bool(self._base_url and self._token)

    def search(self, query: str, *, limit: int = 25) -> dict[str, Any]:
        if not self.configured:
            return {
                "configured": False,
                "query": query,
                "results": [],
                "message": "SOURCEGRAPH_URL and SOURCEGRAPH_TOKEN required",
            }
        # Non-streaming endpoint returns structured JSON with resultCount
        url = f"{self._base_url}/.api/search"
        resp = self._client.request(
            "POST",
            url,
            headers={
                "Authorization": f"token {self._token}",
                "Content-Type": "application/json",
            },
            json_body={"query": query, "patternType": "literal", "maxResults": limit},
        )
        if not resp.ok:
            return {"configured": True, "query": query, "results": [], "error": resp.error}
        results = resp.body if isinstance(resp.body, list) else [resp.body]
        # Use actual resultCount from the API response when available
        match_count = (
            resp.body.get("resultCount") if isinstance(resp.body, dict)
            else len(results)
        )
        return {
            "configured": True,
            "query": query,
            "results": results,
            "result_count": match_count,
        }
