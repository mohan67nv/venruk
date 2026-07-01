"""NE-1 — extended rule taxonomy validator."""

from __future__ import annotations

import pytest

from venruk.scanners.rulepack.validator import (
    RuleValidationError,
    validate_native_engine_rule_id,
    validate_rule_id,
)


@pytest.mark.parametrize(
    "rule_id",
    [
        "CC-HDR-001",
        "CC-PRV-002",
        "CC-AUTH-010",
        "CC-API-003",
        "CC-AI-001",
        "CC-DELTA-001",
        "CC-LOGIC-001",
        "CC-INFRA-015",
    ],
)
def test_native_engine_rule_ids_accepted(rule_id: str) -> None:
    validate_rule_id(rule_id)
    validate_native_engine_rule_id(rule_id)


def test_unknown_category_rejected() -> None:
    with pytest.raises(RuleValidationError):
        validate_native_engine_rule_id("CC-UNKNOWN-001")
