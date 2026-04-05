"""TF-5 ComplianceReporter — SOC2/ISO evidence package generator."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.compliance.standards import StandardsComplianceEngine


@dataclass(frozen=True)
class ComplianceEvidencePackage:
    package_version: str
    generated_at: datetime
    frameworks: tuple[str, ...]
    controls: dict[str, Any]
    audit_summary: dict[str, Any]
    scan_summary: dict[str, Any]


class ComplianceReporter:
    """Generate auditor-ready evidence bundles."""

    def __init__(self) -> None:
        self._standards = StandardsComplianceEngine()

    def generate(
        self,
        findings: list[Any],
        *,
        scan_id: str = "",
        audit_log_path: Path | None = None,
    ) -> ComplianceEvidencePackage:
        report = self._standards.compliance_report(findings)
        audit_lines = 0
        if audit_log_path and audit_log_path.exists():
            audit_lines = len(audit_log_path.read_text().strip().splitlines())

        return ComplianceEvidencePackage(
            package_version="compliance-evidence.v1",
            generated_at=datetime.now(UTC),
            frameworks=tuple(report.get("frameworks", ())),
            controls=report.get("mappings", {}),
            audit_summary={"audit_events": audit_lines},
            scan_summary={
                "scan_id": scan_id,
                "finding_count": len(findings),
                "controls_triggered": report.get("controls_triggered", 0),
            },
        )

    def export_json(self, package: ComplianceEvidencePackage, output: Path) -> Path:
        payload = {
            "package_version": package.package_version,
            "generated_at": package.generated_at.isoformat(),
            "frameworks": list(package.frameworks),
            "controls": package.controls,
            "audit_summary": package.audit_summary,
            "scan_summary": package.scan_summary,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2))
        return output
