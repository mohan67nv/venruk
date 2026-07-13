"""Unified SARIF normalizer for external scanner ingestion (MRP-07 / ES5)."""

from __future__ import annotations

import uuid
from typing import Any

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)

_SEVERITY_MAP = {
    "error": Severity.HIGH,
    "warning": Severity.MEDIUM,
    "note": Severity.LOW,
    "none": Severity.INFO,
}

_KNOWN_TOOLS = frozenset({"codeql", "semgrep", "sonarqube", "sonar", "checkov", "github-codeql"})


def detect_sarif_tool(data: dict[str, Any]) -> str:
    for run in data.get("runs", []):
        name = run.get("tool", {}).get("driver", {}).get("name", "")
        if name:
            return str(name)
    return "sarif-tool"


def normalize_sarif_document(data: dict[str, Any]) -> list[Finding]:
    """Parse SARIF 2.1 runs into canonical Finding objects."""
    findings: list[Finding] = []
    for run in data.get("runs", []):
        tool_name = str(run.get("tool", {}).get("driver", {}).get("name", "sarif-tool"))
        scanner = _scanner_name(tool_name)
        for result in run.get("results", []):
            findings.append(_result_to_finding(result, scanner=scanner, tool_name=tool_name))
    return findings


def deduplicate_findings(findings: list[Finding]) -> list[Finding]:
    """Collapse duplicate external findings (same rule + file + line)."""
    seen: set[tuple[str, str, int]] = set()
    unique: list[Finding] = []
    for finding in findings:
        loc = finding.location
        key = (finding.rule_id, loc.file_path if loc else "", loc.start_line if loc else 0)
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    return unique


def _scanner_name(tool_name: str) -> str:
    lowered = tool_name.lower().replace(" ", "-")
    for known in _KNOWN_TOOLS:
        if known in lowered:
            return f"external-{known}"
    return f"external-{lowered}"


def _result_to_finding(result: dict[str, Any], *, scanner: str, tool_name: str) -> Finding:
    rule_id = result.get("ruleId") or result.get("rule_id") or str(uuid.uuid4())[:8]
    message = result.get("message", {})
    if isinstance(message, dict):
        raw_text = message.get("text")
        text = str(raw_text) if raw_text is not None else "No message"
    else:
        text = str(message or "No message")
    level = str(result.get("level", "warning")).lower()
    severity = _SEVERITY_MAP.get(level, Severity.MEDIUM)

    file_path = "unknown"
    start_line = 1
    end_line = 1
    locations = result.get("locations") or []
    if locations:
        phys = locations[0].get("physicalLocation") or {}
        file_path = str(phys.get("artifactLocation", {}).get("uri", "unknown"))
        region = phys.get("region") or {}
        start_line = int(region.get("startLine") or 1)
        end_line = int(region.get("endLine") or start_line)

    return Finding(
        id=rule_id,
        title=f"{tool_name}: {rule_id}",
        description=text,
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.MEDIUM,
        location=Location(file_path=file_path, start_line=start_line, end_line=end_line),
        rule_id=rule_id,
        scanner=scanner,
    )
