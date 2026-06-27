"""Standards Compliance Engine — map findings to SOC2/ISO/NIST controls."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ControlMapping:
    control_id: str
    framework: str
    title: str
    finding_rule_ids: tuple[str, ...] = ()


SOC2_MAPPINGS: tuple[ControlMapping, ...] = (
    ControlMapping("CC6.1", "SOC2", "Logical access controls", ("SECRET-", "SAST-", "DEP-")),
    ControlMapping("CC7.1", "SOC2", "Detection of security events", ("SAST-", "ARCH-")),
    ControlMapping("CC8.1", "SOC2", "Change management", ("ARCH-", "QUALITY-")),
)

ISO27001_MAPPINGS: tuple[ControlMapping, ...] = (
    ControlMapping("A.8.28", "ISO27001", "Secure coding", ("SAST-", "QUALITY-")),
    ControlMapping("A.8.9", "ISO27001", "Configuration management", ("CONFIG-", "IAC-")),
)


class StandardsComplianceEngine:
    """Map findings to compliance control frameworks."""

    def __init__(
        self,
        mappings: tuple[ControlMapping, ...] | None = None,
    ) -> None:
        self.mappings = mappings or SOC2_MAPPINGS + ISO27001_MAPPINGS

    def map_findings(self, findings: list[Any]) -> dict[str, list[str]]:
        """Return control_id → list of finding ids."""
        result: dict[str, list[str]] = {}
        for finding in findings:
            rule_id = getattr(finding, "rule_id", "") or ""
            fid = getattr(finding, "id", "")
            for mapping in self.mappings:
                if any(rule_id.startswith(prefix) for prefix in mapping.finding_rule_ids):
                    result.setdefault(mapping.control_id, []).append(fid)
        return result

    def compliance_report(self, findings: list[Any]) -> dict[str, Any]:
        mapped = self.map_findings(findings)
        return {
            "frameworks": ["SOC2", "ISO27001"],
            "controls_triggered": len(mapped),
            "mappings": mapped,
        }
