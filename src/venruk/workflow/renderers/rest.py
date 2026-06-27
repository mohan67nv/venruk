"""REST API review renderer."""
from __future__ import annotations

import json

from venruk.workflow.models import RenderTarget, Review
from venruk.workflow.renderers.json_renderer import JSONRenderer


class RESTRenderer:
    target = RenderTarget.REST

    def render(self, review: Review, **kwargs) -> dict:
        raw = JSONRenderer().render(review)
        body = json.loads(raw)
        return {
            "api_version": "workflow/1.0",
            "review": body,
            "links": {
                "sarif": f"/api/reviews/{review.review_id}/sarif",
                "markdown": f"/api/reviews/{review.review_id}/markdown",
            },
        }
