"""SARIF export from Review object."""
from __future__ import annotations

import json

from venruk.core.models import ScanResult
from venruk.reports.sarif import generate_sarif_report
from venruk.workflow.models import RenderTarget, Review


class SARIFReviewRenderer:
    target = RenderTarget.SARIF

    def render(self, review: Review, **kwargs) -> str:
        stub = ScanResult(
            project_name=review.repo_id,
            findings=list(review.findings),
            scanners_run=["workflow"],
            scan_id=review.scan_id,
            metadata={
                "venruk_review": {
                    "review_id": review.review_id,
                    "status": review.status.value,
                    "recommendation_count": len(review.recommendations),
                    "content_hash": review.content_hash,
                    "platform_version": review.platform_version.to_dict(),
                }
            },
        )
        sarif = generate_sarif_report(stub)
        doc = json.loads(sarif)
        if doc.get("runs"):
            doc["runs"][0].setdefault("properties", {})["venruk:review"] = review.to_dict()
        return json.dumps(doc, indent=2, default=str)
