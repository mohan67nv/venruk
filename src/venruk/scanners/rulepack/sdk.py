"""P6-8 — custom org rule SDK v1 (declarative Semgrep-style rules)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from venruk.core.models import Finding, FindingCategory, Location, ScanContext, Severity, ConfidenceLevel
from venruk.scanners.rulepack.models import (
    RuleCategory,
    RuleDefinition,
    RuleMetadata,
    RuleSeverity,
    build_rule_trust,
)
from venruk.scanners.rulepack.validator import validate_rule_id


@dataclass(frozen=True)
class CustomRuleSpec:
    """Declarative custom rule definition."""

    rule_id: str
    title: str
    pattern: str
    language: str
    severity: str = "medium"
    category: str = "quality"
    description: str = ""
    pack_id: str = "org-custom"
    pack_version: str = "1.0.0"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CustomRuleSpec:
        return cls(
            rule_id=str(data["rule_id"]),
            title=str(data.get("title", data["rule_id"])),
            pattern=str(data["pattern"]),
            language=str(data.get("language", "python")),
            severity=str(data.get("severity", "medium")),
            category=str(data.get("category", "quality")),
            description=str(data.get("description", "")),
            pack_id=str(data.get("pack_id", "org-custom")),
            pack_version=str(data.get("pack_version", "1.0.0")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "pattern": self.pattern,
            "language": self.language,
            "severity": self.severity,
            "category": self.category,
            "description": self.description,
            "pack_id": self.pack_id,
            "pack_version": self.pack_version,
        }


class CustomRuleSDK:
    """Compile declarative org rules into executable ``RuleDefinition`` objects."""

    _SEVERITY_MAP = {
        "critical": RuleSeverity.CRITICAL,
        "high": RuleSeverity.HIGH,
        "medium": RuleSeverity.MEDIUM,
        "low": RuleSeverity.LOW,
        "info": RuleSeverity.INFO,
    }
    _CATEGORY_MAP = {
        "injection": RuleCategory.INJECTION,
        "crypto": RuleCategory.CRYPTO,
        "secrets": RuleCategory.SECRETS,
        "iac": RuleCategory.IAC,
        "supply_chain": RuleCategory.SUPPLY_CHAIN,
        "config": RuleCategory.CONFIG,
        "quality": RuleCategory.QUALITY,
        "web": RuleCategory.WEB,
    }

    def validate_spec(self, spec: CustomRuleSpec) -> list[str]:
        errors: list[str] = []
        try:
            validate_rule_id(spec.rule_id)
        except Exception as exc:
            errors.append(str(exc))
        if not spec.pattern.strip():
            errors.append("pattern is required")
        if not spec.language.strip():
            errors.append("language is required")
        try:
            re.compile(spec.pattern)
        except re.error as exc:
            errors.append(f"invalid pattern: {exc}")
        return errors

    def compile(self, spec: CustomRuleSpec) -> RuleDefinition:
        errors = self.validate_spec(spec)
        if errors:
            raise ValueError("; ".join(errors))

        pattern = re.compile(spec.pattern)
        severity = self._SEVERITY_MAP.get(spec.severity.lower(), RuleSeverity.MEDIUM)
        category = self._CATEGORY_MAP.get(spec.category.lower(), RuleCategory.QUALITY)

        def execute(context: ScanContext, file_path: str, content: str) -> list[Finding]:
            del context
            if spec.language not in file_path and not file_path.endswith(".py"):
                return []
            if not pattern.search(content):
                return []
            return [
                Finding(
                    id=f"{spec.rule_id}:{file_path}:1",
                    title=spec.title,
                    description=spec.description or f"Matched pattern {spec.pattern}",
                    severity=_to_core_severity(severity),
                    category=_to_core_category(category),
                    confidence=ConfidenceLevel.HIGH,
                    location=Location(file_path=file_path, start_line=1, end_line=1),
                    rule_id=spec.rule_id,
                    scanner="custom-rule-sdk",
                )
            ]

        trust = build_rule_trust(
            rule_id=spec.rule_id,
            pack_id=spec.pack_id,
            pack_version=spec.pack_version,
            content=f"{spec.rule_id}:{spec.pattern}",
        )
        metadata = RuleMetadata(
            rule_id=spec.rule_id,
            title=spec.title,
            description=spec.description,
            category=category,
            severity=severity,
            languages=(spec.language,),
            trust=trust,
        )
        return RuleDefinition(metadata=metadata, execute=execute)


def _to_core_severity(severity: RuleSeverity) -> Severity:
    return Severity(severity.value)


def _to_core_category(category: RuleCategory) -> FindingCategory:
    mapping = {
        RuleCategory.INJECTION: FindingCategory.SECURITY,
        RuleCategory.SECRETS: FindingCategory.SECRET,
        RuleCategory.QUALITY: FindingCategory.QUALITY,
        RuleCategory.CONFIG: FindingCategory.CONFIGURATION,
    }
    return mapping.get(category, FindingCategory.QUALITY)
