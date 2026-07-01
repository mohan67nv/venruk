import json
import uuid
from pathlib import Path
from typing import Any

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanContext,
    Severity,
)
from venruk.plugins.base import BaseScannerPlugin
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class ExternalScannerPlugin(BaseScannerPlugin):
    _name = "external"
    _version = "1.0.0"
    _description = "Ingests findings from external scanners (Semgrep, SARIF, Trivy)"
    _categories = ["security", "quality", "dependency"]

    def scan(self, context: ScanContext) -> list[Finding]:
        findings: list[Finding] = []
        reports_dir = Path(context.manifest.root_path) / ".venruk-reports"

        if not reports_dir.exists():
            return findings

        for report_file in reports_dir.glob("*.json"):
            try:
                with open(report_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                # Try to guess format
                if "runs" in data and "version" in data:
                    from venruk.scanners.external.sarif_normalizer import (
                        deduplicate_findings,
                        normalize_sarif_document,
                    )

                    findings.extend(deduplicate_findings(normalize_sarif_document(data)))
                elif "results" in data and "errors" in data:
                    # Semgrep format
                    findings.extend(self._parse_semgrep(data))
                elif "Results" in data and "ArtifactName" in data:
                    # Trivy format
                    findings.extend(self._parse_trivy(data))
                elif isinstance(data, list) and data and "RuleID" in data[0]:
                    # Gitleaks JSON array
                    findings.extend(self._parse_gitleaks(data))
                else:
                    logger.warning("unknown_external_format", file=report_file.name)
            except Exception as e:
                logger.error("external_parser_error", file=report_file.name, error=str(e))

        return findings

    def _parse_semgrep(self, data: dict[str, Any]) -> list[Finding]:
        findings = []
        for result in data.get("results", []):
            extra = result.get("extra", {})
            severity_map = {
                "ERROR": Severity.HIGH,
                "WARNING": Severity.MEDIUM,
                "INFO": Severity.LOW,
            }
            raw_severity = extra.get("severity", "WARNING").upper()
            severity = severity_map.get(raw_severity, Severity.MEDIUM)

            loc = result.get("start", {})
            end_loc = result.get("end", {})

            findings.append(
                Finding(
                    id=result.get("check_id", str(uuid.uuid4())[:8]),
                    title=f"Semgrep: {result.get('check_id')}",
                    description=extra.get("message", "No description provided"),
                    severity=severity,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=result.get("path", "unknown"),
                        start_line=loc.get("line", 1),
                        end_line=end_loc.get("line", 1),
                        start_col=loc.get("col"),
                        end_col=end_loc.get("col"),
                        snippet=extra.get("lines"),
                    ),
                    rule_id=result.get("check_id", "semgrep-rule"),
                    scanner="external-semgrep",
                )
            )
        return findings

    def _parse_trivy(self, data: dict[str, Any]) -> list[Finding]:
        findings = []
        for result in data.get("Results", []):
            target = result.get("Target", "unknown")
            for vuln in result.get("Vulnerabilities", []):
                severity_map = {
                    "CRITICAL": Severity.CRITICAL,
                    "HIGH": Severity.HIGH,
                    "MEDIUM": Severity.MEDIUM,
                    "LOW": Severity.LOW,
                    "UNKNOWN": Severity.INFO,
                }
                severity = severity_map.get(vuln.get("Severity", "MEDIUM").upper(), Severity.MEDIUM)

                findings.append(
                    Finding(
                        id=vuln.get("VulnerabilityID", str(uuid.uuid4())[:8]),
                        title=f"Trivy: {vuln.get('PkgName')} {vuln.get('VulnerabilityID')}",
                        description=vuln.get("Description", vuln.get("Title", "No description")),
                        severity=severity,
                        category=FindingCategory.DEPENDENCY,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(file_path=target, start_line=1, end_line=1),
                        rule_id=vuln.get("VulnerabilityID", "trivy-rule"),
                        scanner="external-trivy",
                        cwe_id=vuln.get("CweIDs", [None])[0] if vuln.get("CweIDs") else None,
                        cvss_score=vuln.get("CVSS", {}).get("nvd", {}).get("V3Score"),
                        fix_suggestion=(
                            f"Upgrade to {vuln.get('FixedVersion')}"
                            if vuln.get("FixedVersion")
                            else None
                        ),
                    )
                )
        return findings

    def _parse_gitleaks(self, data: list[dict[str, Any]]) -> list[Finding]:
        findings = []
        for item in data:
            rule_id = item.get("RuleID", "gitleaks-rule")
            findings.append(
                Finding(
                    id=rule_id,
                    title=f"Gitleaks: {rule_id}",
                    description=item.get("Description", "Secret detected by Gitleaks"),
                    severity=Severity.HIGH,
                    category=FindingCategory.SECURITY,
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(
                        file_path=item.get("File", "unknown"),
                        start_line=item.get("StartLine", 1),
                        end_line=item.get("EndLine", item.get("StartLine", 1)),
                    ),
                    rule_id=rule_id,
                    scanner="external-gitleaks",
                )
            )
        return findings

    def _parse_sarif(self, data: dict[str, Any]) -> list[Finding]:
        findings = []
        for run in data.get("runs", []):
            tool_name = run.get("tool", {}).get("driver", {}).get("name", "sarif-tool")
            for result in run.get("results", []):
                rule_id = result.get("ruleId", str(uuid.uuid4())[:8])
                message = result.get("message", {}).get("text", "No message")

                # Map SARIF levels: error -> HIGH, warning -> MEDIUM, note -> LOW
                level_map = {
                    "error": Severity.HIGH,
                    "warning": Severity.MEDIUM,
                    "note": Severity.LOW,
                    "none": Severity.INFO,
                }
                level = result.get("level", "warning")
                severity = level_map.get(level, Severity.MEDIUM)

                locations = result.get("locations", [])
                file_path = "unknown"
                start_line = 1
                end_line = 1

                if locations:
                    phys_loc = locations[0].get("physicalLocation", {})
                    file_path = phys_loc.get("artifactLocation", {}).get("uri", "unknown")
                    region = phys_loc.get("region", {})
                    start_line = region.get("startLine", 1)
                    end_line = region.get("endLine", start_line)

                findings.append(
                    Finding(
                        id=rule_id,
                        title=f"{tool_name}: {rule_id}",
                        description=message,
                        severity=severity,
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.MEDIUM,
                        location=Location(
                            file_path=file_path, start_line=start_line, end_line=end_line
                        ),
                        rule_id=rule_id,
                        scanner=f"external-{tool_name.lower()}",
                    )
                )
        return findings
