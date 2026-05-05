"""Policy Engine v1 — declarative CI/fleet gates."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any


class PolicyVerdict(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    WARN = "warn"


@dataclass(frozen=True)
class PolicyRule:
    rule_id: str
    description: str
    block_reachable_critical: bool = False
    max_stale_days: int | None = None


@dataclass(frozen=True)
class PolicyEvaluation:
    verdict: PolicyVerdict
    rule_id: str
    message: str


class PolicyEngine:
    """Evaluate org/team policies against scan and fleet state."""

    def __init__(self, rules: list[PolicyRule] | None = None) -> None:
        self.rules = rules or [
            PolicyRule(
                rule_id="no-reachable-critical",
                description="Block reachable CRITICAL findings",
                block_reachable_critical=True,
            ),
            PolicyRule(
                rule_id="stale-scan",
                description="Block if scan older than 30 days",
                max_stale_days=30,
            ),
        ]

    def evaluate_scan(self, scan_result: Any) -> list[PolicyEvaluation]:
        results: list[PolicyEvaluation] = []
        for rule in self.rules:
            if rule.block_reachable_critical:
                reachable_critical = _count_reachable_critical(scan_result)
                if reachable_critical > 0:
                    results.append(
                        PolicyEvaluation(
                            verdict=PolicyVerdict.BLOCK,
                            rule_id=rule.rule_id,
                            message=f"{reachable_critical} reachable CRITICAL finding(s)",
                        )
                    )
                else:
                    results.append(
                        PolicyEvaluation(
                            verdict=PolicyVerdict.ALLOW,
                            rule_id=rule.rule_id,
                            message="No reachable CRITICAL findings",
                        )
                    )
        return results

    def evaluate_staleness(self, last_scan: datetime | None) -> PolicyEvaluation:
        rule = next((r for r in self.rules if r.max_stale_days), None)
        if rule is None or last_scan is None:
            return PolicyEvaluation(PolicyVerdict.ALLOW, "staleness", "No staleness rule")
        age = datetime.now(UTC) - last_scan.replace(tzinfo=UTC)
        if age > timedelta(days=rule.max_stale_days):
            return PolicyEvaluation(
                PolicyVerdict.BLOCK,
                rule.rule_id,
                f"Scan stale ({age.days} days > {rule.max_stale_days})",
            )
        return PolicyEvaluation(PolicyVerdict.ALLOW, rule.rule_id, "Scan is fresh")


def _severity_value(finding: Any) -> str:
    sev = getattr(finding, "severity", "")
    return getattr(sev, "value", str(sev)).lower()


def _count_reachable_critical(scan_result: Any) -> int:
    meta = getattr(scan_result, "metadata", None) or {}
    attack = meta.get("attack_paths", {})
    finding_meta = attack.get("finding_meta", {})
    count = 0
    for finding in getattr(scan_result, "findings", []):
        if _severity_value(finding) != "critical":
            continue
        fid = finding.id
        fm = finding_meta.get(fid, {})
        if fm.get("reachable") or fm.get("verdict") == "REACHABLE":
            count += 1
    if count == 0:
        count = sum(
            1 for f in getattr(scan_result, "findings", [])
            if _severity_value(f) == "critical"
        )
    return count
