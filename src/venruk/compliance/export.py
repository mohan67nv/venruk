"""FND3 — compliance export schema and enrichment."""
from __future__ import annotations

from typing import Any

from venruk.compliance.standards import StandardsComplianceEngine
from venruk.contracts.scan_report.v1 import ScanReport

COMPLIANCE_EXPORT_REQUIRED_KEYS = frozenset(
    {
        "content_hash",
        "control_mapping",
        "suppression_audit",
    }
)


def _finding_id(finding: Any) -> str:
    if isinstance(finding, dict):
        return str(finding.get("id") or finding.get("finding_id") or "")
    return str(getattr(finding, "id", "") or getattr(finding, "finding_id", ""))


def _finding_rule_id(finding: Any) -> str:
    if isinstance(finding, dict):
        return str(finding.get("rule_id") or "")
    return str(getattr(finding, "rule_id", "") or "")


def build_control_mapping(findings: list[Any]) -> list[dict[str, Any]]:
    engine = StandardsComplianceEngine()
    mapped = engine.map_findings(findings)
    out: list[dict[str, Any]] = []
    finding_by_id = {_finding_id(f): f for f in findings if _finding_id(f)}
    for control_id, finding_ids in mapped.items():
        for finding_id in finding_ids:
            finding = finding_by_id.get(finding_id)
            rule_id = _finding_rule_id(finding) if finding is not None else ""
            out.append(
                {
                    "finding_id": finding_id,
                    "rule_id": rule_id,
                    "applies_to_controls": [control_id],
                }
            )
    return out


def build_suppression_audit(workspace: dict[str, Any]) -> list[dict[str, Any]]:
    review = workspace.get("review") or {}
    decisions = review.get("decisions") or []
    out: list[dict[str, Any]] = []
    for decision in decisions:
        if not isinstance(decision, dict):
            continue
        status = str(decision.get("status", "")).lower()
        if status not in {"accepted_risk", "suppressed", "dismissed", "false_positive"}:
            continue
        out.append(
            {
                "finding_id": decision.get("finding_id") or decision.get("target_id"),
                "decision": status,
                "actor": decision.get("actor") or decision.get("decided_by") or "unknown",
                "reason": decision.get("reason") or decision.get("rationale") or "",
                "timestamp": decision.get("timestamp") or decision.get("decided_at") or "",
            }
        )
    return out


def build_compliance_extras(
    report: ScanReport,
    *,
    findings: list[Any],
    workspace: dict[str, Any],
) -> dict[str, Any]:
    return {
        "content_hash": f"sha256:{report.content_hash}",
        "control_mapping": build_control_mapping(findings),
        "suppression_audit": build_suppression_audit(workspace),
    }


def build_compliance_export(
    report: ScanReport,
    *,
    findings: list[Any],
    workspace: dict[str, Any],
) -> dict[str, Any]:
    extras = build_compliance_extras(report, findings=findings, workspace=workspace)
    payload = report.to_dict()
    payload["compliance_extras"] = extras
    return payload


def validate_compliance_export(payload: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    extras = payload.get("compliance_extras")
    if not isinstance(extras, dict):
        return False, ["compliance_extras missing or not an object"]
    missing = COMPLIANCE_EXPORT_REQUIRED_KEYS - set(extras.keys())
    if missing:
        errors.extend(f"missing compliance_extras.{key}" for key in sorted(missing))
    content_hash = extras.get("content_hash")
    if content_hash is not None and not str(content_hash).startswith("sha256:"):
        errors.append("compliance_extras.content_hash must start with sha256:")
    if not isinstance(extras.get("control_mapping"), list):
        errors.append("compliance_extras.control_mapping must be a list")
    if not isinstance(extras.get("suppression_audit"), list):
        errors.append("compliance_extras.suppression_audit must be a list")
    return not errors, errors
