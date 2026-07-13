"""MRP-10 / ENT ES6 — advisory enricher."""
from __future__ import annotations

from venruk.sbom.advisory_enricher import AdvisoryEnricher


def test_enrich_osv_adds_github_metadata() -> None:
    osv = {
        "id": "GHSA-xxxx-yyyy-zzzz",
        "summary": "OSV summary",
        "affected": [{"package": {"name": "requests"}, "ranges": [{"events": [{"introduced": "2.0.0"}]}]}],
        "references": [{"url": "https://osv.dev/GHSA-xxxx"}],
    }
    github = {"GHSA-xxxx-yyyy-zzzz": {"severity": "high", "summary": "GitHub summary"}}
    record = AdvisoryEnricher(github_advisories=github).enrich_osv(osv)
    assert record.source == "osv+github"
    assert record.severity == "high"
    assert record.summary == "GitHub summary"
