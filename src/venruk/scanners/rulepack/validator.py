"""Rule and rule-pack validation."""
from __future__ import annotations

import re

from venruk.scanners.rulepack.models import RuleDefinition, RulePackManifest

_RULE_ID_PATTERN = re.compile(r"^CC-[A-Z0-9]+-\d{3}$")


class RuleValidationError(ValueError):
    pass


def validate_rule_id(rule_id: str) -> None:
    if not _RULE_ID_PATTERN.match(rule_id):
        raise RuleValidationError(
            f"Rule ID {rule_id!r} must match CC-CATEGORY-NNN namespace"
        )


def validate_rule(rule: RuleDefinition) -> list[str]:
    errors: list[str] = []
    meta = rule.metadata
    try:
        validate_rule_id(meta.rule_id)
    except RuleValidationError as exc:
        errors.append(str(exc))
    if not meta.title.strip():
        errors.append(f"Rule {meta.rule_id}: title is required")
    if not meta.languages:
        errors.append(f"Rule {meta.rule_id}: languages must be non-empty")
    if rule.execute is None:
        errors.append(f"Rule {meta.rule_id}: execute callable is required")
    return errors


def validate_pack(manifest: RulePackManifest, rules: list[RuleDefinition]) -> list[str]:
    errors: list[str] = []
    if manifest.rule_count != len(rules):
        errors.append(
            f"Pack {manifest.pack_id}: manifest rule_count {manifest.rule_count} "
            f"!= loaded rules {len(rules)}"
        )
    if not manifest.pack_id:
        errors.append("Pack manifest: pack_id is required")
    seen: set[str] = set()
    for rule in rules:
        if rule.rule_id in seen:
            errors.append(f"Duplicate rule_id {rule.rule_id} in pack {manifest.pack_id}")
        seen.add(rule.rule_id)
        errors.extend(validate_rule(rule))
    return errors
