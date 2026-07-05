"""CI/fleet policy gates — canonical home (migrated from venruk.policy.engine, ADR-009)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any


class CIPolicyVerdict(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    WARN = "warn"


# Back-compat aliases for migrated imports
PolicyVerdict = CIPolicyVerdict


@dataclass(frozen=True)
class CIPolicyRule:
    rule_id: str
    description: str
    block_reachable_critical: bool = False
    max_stale_days: int | None = None


PolicyRule = CIPolicyRule


@dataclass(frozen=True)
class CIPolicyEvaluation:
    verdict: CIPolicyVerdict
    rule_id: str
    message: str


PolicyEvaluation = CIPolicyEvaluation


class CIPolicyEngine:
    """Evaluate org/team policies against scan and fleet state."""

    def __init__(self, rules: list[CIPolicyRule] | None = None) -> None:
        self.rules = rules or [
            CIPolicyRule(
                rule_id="no-reachable-critical",
                description="Block reachable CRITICAL findings",
                block_reachable_critical=True,
            ),
            CIPolicyRule(
                rule_id="stale-scan",
                description="Block if scan older than 30 days",
                max_stale_days=30,
            ),
        ]

    def evaluate_scan(self, scan_result: Any) -> list[CIPolicyEvaluation]:
        results: list[CIPolicyEvaluation] = []
        for rule in self.rules:
            if rule.block_reachable_critical:
                reachable_critical = _count_reachable_critical(scan_result)
                if reachable_critical > 0:
                    results.append(
                        CIPolicyEvaluation(
                            verdict=CIPolicyVerdict.BLOCK,
                            rule_id=rule.rule_id,
                            message=f"{reachable_critical} reachable CRITICAL finding(s)",
                        )
                    )
                else:
                    results.append(
                        CIPolicyEvaluation(
                            verdict=CIPolicyVerdict.ALLOW,
                            rule_id=rule.rule_id,
                            message="No reachable CRITICAL findings",
                        )
                    )
        return results

    def evaluate_staleness(self, last_scan: datetime | None) -> CIPolicyEvaluation:
        rule = next((r for r in self.rules if r.max_stale_days), None)
        if rule is None or last_scan is None:
            return CIPolicyEvaluation(CIPolicyVerdict.ALLOW, "staleness", "No staleness rule")
        age = datetime.now(UTC) - last_scan.replace(tzinfo=UTC)
        if age > timedelta(days=rule.max_stale_days):
            return CIPolicyEvaluation(
                CIPolicyVerdict.BLOCK,
                rule.rule_id,
                f"Scan stale ({age.days} days > {rule.max_stale_days})",
            )
        return CIPolicyEvaluation(CIPolicyVerdict.ALLOW, rule.rule_id, "Scan is fresh")


# Back-compat alias
PolicyEngine = CIPolicyEngine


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
