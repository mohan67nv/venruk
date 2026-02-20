"""
SARIF 2.1.0 report generator.

SARIF (Static Analysis Results Interchange Format) is the industry-standard
JSON schema for static analysis results, natively supported by:
- GitHub Advanced Security (Code Scanning)
- Azure DevOps
- Visual Studio / VS Code
- SonarQube

Spec: https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html

GA-2: codeFlows export
----------------------
When ``ScanResult.metadata["attack_paths"]`` is present (GA-1/GA-1.1 data),
``generate_sarif_report`` injects ``codeFlows`` into each SARIF result whose
finding is REACHABLE and has at least one persisted attack path.

Each attack path becomes one ``threadFlow``; each node in the path becomes one
``threadFlowLocation``.  Location data (``artifactLocation``, ``region``)
comes exclusively from ``node_locations`` — no graph access at export time.

SARIF 2.1.0 §3.36 codeFlow object
SARIF 2.1.0 §3.37 threadFlow object
SARIF 2.1.0 §3.38 threadFlowLocation object
"""
from __future__ import annotations

import json
from datetime import UTC
from pathlib import Path
from typing import Any
from urllib.parse import quote

from venruk.core.models import ConfidenceLevel, Finding, ScanResult, Severity
from venruk.reports._write import atomic_write_text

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

VENRUK_VERSION = "0.2.0"
SARIF_SCHEMA = "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json"

# F-SARIF-CAP: export-only cap on codeFlows per finding.
# GitHub Advanced Security enforces a hard 10 MB SARIF upload limit.
# This cap applies only inside _build_code_flows() and does NOT affect
# ReachabilityAnalyzer, attack_paths.v1 persistence, or GA-3A guardrails.
# The persisted block always retains the full analysis output.
MAX_CODE_FLOWS_PER_FINDING: int = 3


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
    # GA-2: load attack-path block once; build per-finding codeFlows index
    _paths_by_finding, _node_locations = _load_attack_path_index(result.metadata)

    # ── Collect unique rules ─────────────────────────────────────────────────
    rules_map: dict[str, dict[str, Any]] = {}
    for finding in result.findings:
        if finding.rule_id not in rules_map:
            rules_map[finding.rule_id] = _make_rule(finding)

    # ── Build results ────────────────────────────────────────────────────────
    sarif_results = [
        _make_result(f, _paths_by_finding.get(f.id, []), _node_locations)
        for f in result.findings
    ]

    # ── Assemble SARIF document ───────────────────────────────────────────────
    sarif_doc: dict[str, Any] = {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Venruk",
                        "version": VENRUK_VERSION,
                        "informationUri": "https://github.com/mohan67nv/venruk",
                        "organization": "Venruk",
                        "semanticVersion": VENRUK_VERSION,
                        "rules": list(rules_map.values()),
                    }
                },
                "results": sarif_results,
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "startTimeUtc": (result.scan_started_at or result.timestamp).astimezone(UTC).isoformat(),
                        "endTimeUtc": (result.scan_completed_at or result.timestamp).astimezone(UTC).isoformat(),
                        "commandLine": "venruk scan",
                        "toolExecutionNotifications": [],
                    }
                ],
                "properties": {
                    "venruk:schemaVersion": "scan_result.v1",
                    "venruk:scanMode": result.scan_mode.value,
                    "venruk:projectName": result.project_name,
                    "venruk:overallScore": round(result.scores.overall_score, 1),
                    "venruk:grade": result.scores.grade.value,
                    "venruk:filesScanned": result.files_scanned,
                },
            }
        ],
    }

    sarif_str = json.dumps(sarif_doc, indent=2, default=str)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(output_path, sarif_str)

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


def _make_result(
    finding: Finding,
    attack_paths: list[dict[str, Any]] | None = None,
    node_locations: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a SARIF result from a Finding.

    GA-2: ``attack_paths`` is the list of AttackPath dicts for this finding
    (already filtered to this finding_id by the caller).  When non-empty,
    ``codeFlows`` is injected.  ``node_locations`` maps node_id → location dict.
    """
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
            "venruk/v1": finding.fingerprint or "",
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

    # GA-2: inject codeFlows when attack paths are available
    code_flows = _build_code_flows(attack_paths or [], node_locations or {})
    if code_flows:
        result["codeFlows"] = code_flows

    return result


# ── GA-2: codeFlows helpers (pure, no I/O) ────────────────────────────────────

def _load_attack_path_index(
    metadata: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    """
    Load the attack_paths.v1 block from ScanResult.metadata and build a
    per-finding index of attack-path dicts.

    Returns:
        (paths_by_finding_id, node_locations)

    Both dicts are empty when the block is absent (old scans or skipped
    RiskStage) — callers receive empty iterables and emit no codeFlows.
    Never raises.
    """
    try:
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        block = load_attack_paths_block(metadata)
    except Exception:
        return {}, {}

    if block is None:
        return {}, {}

    paths_by_finding: dict[str, list[dict[str, Any]]] = {}
    for ap in block.attack_paths:
        paths_by_finding.setdefault(ap.finding_id, []).append({
            "id": ap.id,
            "path": list(ap.path),
        })

    return paths_by_finding, dict(block.node_locations)


def _build_thread_flow_location(
    node_id: str,
    node_locations: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """
    Build one SARIF ``threadFlowLocation`` object for a single path node.

    Always emits a ``location.message`` containing the node_id so consumers
    can identify the node even when physical location data is absent.

    Physical location data (``artifactLocation``, ``region``) is populated
    only when the node appears in ``node_locations`` with a ``file_path``.
    A partial entry (file_path but no start_line/end_line) emits the URI
    without a region so the SARIF remains valid.

    SARIF 2.1.0 §3.38
    """
    tfl: dict[str, Any] = {
        "location": {
            "message": {"text": node_id},
        }
    }

    loc = node_locations.get(node_id)
    if loc and loc.get("file_path"):
        artifact: dict[str, Any] = {
            "uri": _to_uri(loc["file_path"]),
            "uriBaseId": "%SRCROOT%",
        }
        phys: dict[str, Any] = {"artifactLocation": artifact}

        start = loc.get("start_line")
        end   = loc.get("end_line")
        if start is not None or end is not None:
            region: dict[str, Any] = {}
            if start is not None:
                region["startLine"] = start
            if end is not None:
                region["endLine"] = end
            phys["region"] = region

        tfl["location"]["physicalLocation"] = phys

    return tfl


def _build_code_flows(
    attack_paths: list[dict[str, Any]],
    node_locations: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Build the SARIF ``codeFlows`` list for one finding.

    Each attack path becomes one ``threadFlow``; each node in the path
    becomes one ``threadFlowLocation``.

    Returns an empty list when ``attack_paths`` is empty so the caller
    knows to omit the ``codeFlows`` key entirely (keeping SARIF minimal
    for non-reachable findings).

    F-SARIF-CAP: only the first ``MAX_CODE_FLOWS_PER_FINDING`` paths are
    exported.  This is an export-only cap; it does not affect the persisted
    ``attack_paths.v1`` block or the analysis results.  Paths are exported
    in persisted order — no re-ranking or confidence recalculation.

    SARIF 2.1.0 §3.36–3.38.
    """
    if not attack_paths:
        return []

    thread_flows = []
    for ap in attack_paths[:MAX_CODE_FLOWS_PER_FINDING]:
        locations = [
            _build_thread_flow_location(node_id, node_locations)
            for node_id in ap.get("path", [])
        ]
        thread_flows.append({"locations": locations})

    return [{"threadFlows": thread_flows}]


def _to_uri(file_path: str) -> str:
    """Convert a file path to a URI-safe relative path."""
    # Forward slashes, no drive letter, encode special chars
    path = file_path.replace("\\", "/")
    # Remove leading slashes for relative URI
    while path.startswith("/"):
        path = path[1:]
    return quote(path, safe="/.")
