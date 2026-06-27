"""JSON review renderer."""
from __future__ import annotations

import json

from venruk.workflow.models import RenderTarget, Review


class JSONRenderer:
    target = RenderTarget.JSON

    def render(self, review: Review, **kwargs) -> str:
        payload = review.to_dict()
        payload["recommendations"] = [g.to_dict() for g in review.recommendations]
        payload["suggested_fixes"] = [f.to_dict() for f in review.suggested_fixes]
        return json.dumps(payload, indent=2, default=str)
