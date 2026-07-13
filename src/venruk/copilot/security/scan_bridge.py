"""Bridge CC-AI-* scan findings to runtime prompt_guard expectations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.core.models import Finding
from venruk.copilot.security.prompt_guard import PromptInjectionGuard


@dataclass(frozen=True)
class ScanBridgeExpectation:
    rule_id: str
    guard_reason: str
    runtime_check: str
    blocked_by_default: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "guard_reason": self.guard_reason,
            "runtime_check": self.runtime_check,
            "blocked_by_default": self.blocked_by_default,
        }


_RULE_TO_GUARD: dict[str, ScanBridgeExpectation] = {
    "CC-AI-001": ScanBridgeExpectation(
        "CC-AI-001",
        "exfiltration",
        "PromptInjectionGuard.check before tool shell invoke",
    ),
    "CC-AI-002": ScanBridgeExpectation(
        "CC-AI-002",
        "instruction_override",
        "Block eval/exec paths on model output",
    ),
    "CC-AI-003": ScanBridgeExpectation(
        "CC-AI-003",
        "exfiltration",
        "Parameterized SQL only; scan + policy gate",
    ),
    "CC-AI-004": ScanBridgeExpectation(
        "CC-AI-004",
        "instruction_override",
        "Require human approval before auto-execute tools",
    ),
    "CC-AI-005": ScanBridgeExpectation(
        "CC-AI-005",
        "instruction_override",
        "MCP tool registration must set require_approval",
    ),
    "CC-AI-006": ScanBridgeExpectation(
        "CC-AI-006",
        "instruction_override",
        "Fail-closed tool handler; no silent except pass",
    ),
    "CC-AI-007": ScanBridgeExpectation(
        "CC-AI-007",
        "exfiltration",
        "EvidenceBadge required before render",
    ),
    "CC-AI-008": ScanBridgeExpectation(
        "CC-AI-008",
        "instruction_override",
        "Static system prompt; user content in user role",
    ),
    "CC-AI-009": ScanBridgeExpectation(
        "CC-AI-009",
        "instruction_override",
        "No string concat into system prompt",
    ),
    "CC-AI-010": ScanBridgeExpectation(
        "CC-AI-010",
        "exfiltration",
        "Sandbox template render for LLM output",
    ),
}


def bridge_expectations_for_findings(findings: list[Finding]) -> list[ScanBridgeExpectation]:
    """Map scan findings to prompt_guard-aligned runtime expectations."""
    seen: set[str] = set()
    out: list[ScanBridgeExpectation] = []
    for finding in findings:
        rid = finding.rule_id or ""
        if not rid.startswith("CC-AI-") or rid in seen:
            continue
        exp = _RULE_TO_GUARD.get(rid)
        if exp:
            seen.add(rid)
            out.append(exp)
    return out


def validate_finding_against_guard(finding: Finding, query: str) -> dict[str, Any]:
    """
    Check whether a runtime query would be blocked by prompt_guard
    for a given CC-AI finding category.
    """
    exp = _RULE_TO_GUARD.get(finding.rule_id or "")
    guard = PromptInjectionGuard()
    result = guard.check(query)
    return {
        "finding_rule_id": finding.rule_id,
        "expectation": exp.to_dict() if exp else None,
        "guard_allowed": result.allowed,
        "guard_reason": result.reason,
        "aligned": (not result.allowed) if exp and exp.blocked_by_default else True,
    }


def bridge_report(findings: list[Finding]) -> dict[str, Any]:
    """Summary report for evidence JSON and CI gates."""
    ai_findings = [f for f in findings if (f.rule_id or "").startswith("CC-AI-")]
    expectations = bridge_expectations_for_findings(ai_findings)
    return {
        "schema": "ai-trust-scan-bridge/1.0",
        "ai_finding_count": len(ai_findings),
        "expectations": [e.to_dict() for e in expectations],
        "covered_rules": sorted({e.rule_id for e in expectations}),
    }
