"""Static file serving for Next.js ``output: export`` artifacts."""
from __future__ import annotations

from starlette.responses import Response
from starlette.staticfiles import StaticFiles


class NextExportStaticFiles(StaticFiles):
    """Serve exported Face pages at clean URLs (``/engineering`` → ``engineering.html``)."""

    async def get_response(self, path: str, scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code != 404 or scope.get("method") != "GET":
            return response

        normalized = path.rstrip("/")
        if not normalized:
            return response

        leaf = normalized.split("/")[-1]
        if "." in leaf:
            return response

        html_path = f"{normalized}.html"
        html_response = await super().get_response(html_path, scope)
        if html_response.status_code != 404:
            return html_response

        return response
