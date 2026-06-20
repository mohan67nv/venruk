"""MRP-07 / ES5 — SARIF normalizer tests."""
from __future__ import annotations

from venruk.scanners.external.sarif_normalizer import (
    deduplicate_findings,
    detect_sarif_tool,
    normalize_sarif_document,
)


def _sample_sarif(rule_id: str = "RULE-1", uri: str = "app.py") -> dict:
    return {
        "version": "2.1.0",
        "runs": [
            {
                "tool": {"driver": {"name": "CodeQL"}},
                "results": [
                    {
                        "ruleId": rule_id,
                        "level": "error",
                        "message": {"text": "SQL injection risk"},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": uri},
                                    "region": {"startLine": 10, "endLine": 10},
                                }
                            }
                        ],
                    }
                ],
            }
        ],
    }


def test_detect_sarif_tool() -> None:
    assert detect_sarif_tool(_sample_sarif()) == "CodeQL"


def test_normalize_sarif_document() -> None:
    findings = normalize_sarif_document(_sample_sarif())
    assert len(findings) == 1
    assert findings[0].rule_id == "RULE-1"
    assert findings[0].scanner == "external-codeql"


def test_deduplicate_same_cve_twice() -> None:
    doc = _sample_sarif()
    findings = normalize_sarif_document(doc) + normalize_sarif_document(doc)
    assert len(deduplicate_findings(findings)) == 1
