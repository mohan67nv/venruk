"""
SARIF 2.1.0 report generator.

SARIF (Static Analysis Results Interchange Format) is the industry-standard
JSON schema for static analysis results, natively supported by:
- GitHub Advanced Security (Code Scanning)
- Azure DevOps
- Visual Studio / VS Code
- SonarQube

Spec: https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html
"""
from __future__ import annotations

import json
from datetime import UTC
from pathlib import Path
from typing import Any
from urllib.parse import quote

from codecto.core.models import ConfidenceLevel, Finding, ScanResult, Severity

# SARIF severity mapping
_SEVERITY_TO_SARIF_LEVEL: dict[Severity, str] = {
    Severity.CRITICAL: "error",
    Severity.HIGH: "error",
    Severity.MEDIUM: "warning",
    Severity.LOW: "note",
    Severity.INFO: "none",
}

_SEVERITY_TO_SARIF_RANK: dict[Severity, float] = {
    Severity.CRITICAL: 9.5,
    Severity.HIGH: 7.5,
    Severity.MEDIUM: 5.0,
    Severity.LOW: 2.5,
    Severity.INFO: 0.0,
}

_CONFIDENCE_TO_SARIF: dict[ConfidenceLevel, float] = {
    ConfidenceLevel.HIGH: 1.0,
    ConfidenceLevel.MEDIUM: 0.7,
    ConfidenceLevel.LOW: 0.4,
}

CODECTO_VERSION = "0.2.0"
SARIF_SCHEMA = "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json"


def generate_sarif_report(
    result: ScanResult,
    output_path: Path | None = None,
) -> str:
    """
    Generate a SARIF 2.1.0 compliant report from a ScanResult.

    Args:
        result: The completed scan result.
        output_path: If provided, write the SARIF JSON to this file.

    Returns:
        SARIF JSON string.
    """
    # ── Collect unique rules ─────────────────────────────────────────────────
    rules_map: dict[str, dict[str, Any]] = {}
    for finding in result.findings:
        if finding.rule_id not in rules_map:
            rules_map[finding.rule_id] = _make_rule(finding)

    # ── Build results ────────────────────────────────────────────────────────
    sarif_results = [_make_result(f) for f in result.findings]

    # ── Assemble SARIF document ───────────────────────────────────────────────
    sarif_doc: dict[str, Any] = {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "CodeCTO",
                        "version": CODECTO_VERSION,
                        "informationUri": "https://github.com/mohan67nv/codeCTO",
                        "organization": "CodeCTO",
                        "semanticVersion": CODECTO_VERSION,
                        "rules": list(rules_map.values()),
                    }
                },
                "results": sarif_results,
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "startTimeUtc": (result.scan_started_at or result.timestamp).astimezone(UTC).isoformat(),
                        "endTimeUtc": (result.scan_completed_at or result.timestamp).astimezone(UTC).isoformat(),
                        "commandLine": "codecto scan",
                        "toolExecutionNotifications": [],
                    }
                ],
                "properties": {
                    "codecto:schemaVersion": "scan_result.v1",
                    "codecto:scanMode": result.scan_mode.value,
                    "codecto:projectName": result.project_name,
                    "codecto:overallScore": round(result.scores.overall_score, 1),
                    "codecto:grade": result.scores.grade.value,
                    "codecto:filesScanned": result.files_scanned,
                },
            }
        ],
    }

    sarif_str = json.dumps(sarif_doc, indent=2, default=str)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(sarif_str, encoding="utf-8")

    return sarif_str


def _make_rule(finding: Finding) -> dict[str, Any]:
    """Build a SARIF rule descriptor from a Finding."""
    rule: dict[str, Any] = {
        "id": finding.rule_id,
        "name": finding.title.replace(" ", ""),
        "shortDescription": {"text": finding.title},
        "fullDescription": {"text": finding.description[:1000]},
        "defaultConfiguration": {
            "level": _SEVERITY_TO_SARIF_LEVEL.get(finding.severity, "warning"),
            "rank": _SEVERITY_TO_SARIF_RANK.get(finding.severity, 5.0),
        },
        "properties": {
            "category": finding.category.value,
            "tags": [finding.category.value, finding.scanner],
        },
    }

    # Add help text with fix suggestion
    if finding.fix_suggestion:
        rule["help"] = {"text": finding.fix_suggestion}

    # Add CWE/OWASP references
    relationships = []
    if finding.cwe_id:
        relationships.append({
            "target": {
                "id": finding.cwe_id,
                "index": 0,
                "toolComponent": {"name": "CWE", "index": 0},
            },
            "kinds": ["superset"],
        })
    if relationships:
        rule["relationships"] = relationships

    return rule


def _make_result(finding: Finding) -> dict[str, Any]:
    """Build a SARIF result from a Finding."""
    result: dict[str, Any] = {
        "ruleId": finding.rule_id,
        "level": _SEVERITY_TO_SARIF_LEVEL.get(finding.severity, "warning"),
        "rank": _SEVERITY_TO_SARIF_RANK.get(finding.severity, 5.0),
        "message": {
            "text": finding.description[:500],
        },
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": _to_uri(finding.location.file_path),
                        "uriBaseId": "%SRCROOT%",
                    },
                    "region": {
                        "startLine": max(1, finding.location.start_line),
                        "endLine": max(1, finding.location.end_line),
                        **({"startColumn": finding.location.start_col + 1} if finding.location.start_col is not None else {}),
                    },
                }
            }
        ],
        "fingerprints": {
            "codecto/v1": finding.fingerprint or "",
        },
        "properties": {
            "severity": finding.severity.value,
            "confidence": finding.confidence.value,
            "scanner": finding.scanner,
            **({"cweId": finding.cwe_id} if finding.cwe_id else {}),
            **({"owaspId": finding.owasp_id} if finding.owasp_id else {}),
            **({"cvssScore": finding.cvss_score} if finding.cvss_score else {}),
        },
    }

    # Attach fix information if available
    if finding.fix_suggestion:
        result["fixes"] = [
            {
                "description": {"text": finding.fix_suggestion},
            }
        ]

    # Related locations (snippet)
    if finding.location.snippet:
        result["relatedLocations"] = [
            {
                "id": 1,
                "message": {"text": f"Code: {finding.location.snippet[:200]}"},
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": _to_uri(finding.location.file_path),
                        "uriBaseId": "%SRCROOT%",
                    },
                    "region": {"startLine": max(1, finding.location.start_line)},
                },
            }
        ]

    return result


def _to_uri(file_path: str) -> str:
    """Convert a file path to a URI-safe relative path."""
    # Forward slashes, no drive letter, encode special chars
    path = file_path.replace("\\", "/")
    # Remove leading slashes for relative URI
    while path.startswith("/"):
        path = path[1:]
    return quote(path, safe="/.")
