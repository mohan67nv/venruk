"""P6-12 — fleet learning privacy audit helpers."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any

_FORBIDDEN_KEYS = frozenset(
    {
        "tenant_id",
        "tenant_name",
        "repo_name",
        "repository",
        "email",
        "actor",
        "subject",
        "organization_name",
    }
)
_EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


@dataclass(frozen=True)
class FleetPrivacyAuditResult:
    passed: bool
    violations: tuple[str, ...]
    anonymized_fields: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "violations": list(self.violations),
            "anonymized_fields": list(self.anonymized_fields),
        }


class FleetLearningPrivacyAuditor:
    """Validate anonymized fleet learning payloads per FINAL_VENRUK_2031."""

    MIN_COHORT_SIZE = 10

    @staticmethod
    def hash_tenant(tenant_id: str) -> str:
        return hashlib.sha256(tenant_id.encode("utf-8")).hexdigest()[:16]

    def audit_contribution(self, payload: dict[str, Any]) -> FleetPrivacyAuditResult:
        violations: list[str] = []
        anonymized: list[str] = []
        for key in payload:
            if key in _FORBIDDEN_KEYS:
                violations.append(f"forbidden_key:{key}")
        serialized = str(payload)
        if _EMAIL_PATTERN.search(serialized):
            violations.append("email_pattern_detected")
        if "tenant_id" not in payload and "tenant_hash" in payload:
            anonymized.append("tenant_hash")
        return FleetPrivacyAuditResult(
            passed=len(violations) == 0,
            violations=tuple(violations),
            anonymized_fields=tuple(anonymized),
        )

    def validate_cohort_export(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        violations: list[str] = []
        for index, row in enumerate(rows):
            result = self.audit_contribution(row)
            if not result.passed:
                violations.extend(f"row_{index}:{item}" for item in result.violations)
        return {
            "row_count": len(rows),
            "min_cohort_size": self.MIN_COHORT_SIZE,
            "cohort_size_ok": len(rows) >= self.MIN_COHORT_SIZE,
            "passed": not violations and len(rows) >= self.MIN_COHORT_SIZE,
            "violations": violations,
        }
