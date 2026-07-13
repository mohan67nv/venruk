"""Intelligence hints for CC-LOGIC findings — pattern + compose, not symbolic analysis."""

from __future__ import annotations

from typing import Any

from venruk.core.models import Finding

_COMPOSE_PACK = "compose-logic-semgrep.yaml"

_HINTS: dict[str, str] = {
    "CC-LOGIC-001": "TOCTOU between exists() and open(); prefer atomic file creation.",
    "CC-LOGIC-002": "Temp file race; use O_EXCL or NamedTemporaryFile(delete=True).",
    "CC-LOGIC-003": "Check-then-set on global flag; add threading.Lock.",
    "CC-LOGIC-004": "Lazy singleton without lock; initialize at module scope or lock.",
    "CC-LOGIC-005": "Shared dict mutation without lock; serialize access.",
    "CC-LOGIC-006": "Counter increment race; use DB/atomic counter.",
}


def logic_hints_for_findings(findings: list[Finding]) -> list[dict[str, Any]]:
    """Return pilot logic hints for CC-LOGIC scan findings."""
    seen: set[str] = set()
    hints: list[dict[str, Any]] = []
    for finding in findings:
        rid = finding.rule_id or ""
        if not rid.startswith("CC-LOGIC-") or rid in seen:
            continue
        seen.add(rid)
        hints.append(
            {
                "rule_id": rid,
                "hint": _HINTS.get(rid, "Review concurrency and ordering assumptions."),
                "compose_pack": _COMPOSE_PACK,
                "severity": finding.severity.value if finding.severity else "medium",
            }
        )
    return hints


def pilot_pattern_count(findings: list[Finding]) -> int:
    """Count distinct CC-LOGIC rule families with hints (NE-5 gate: ≥3)."""
    return len({f.rule_id for f in findings if (f.rule_id or "").startswith("CC-LOGIC-")})


def logic_hints_report(findings: list[Finding]) -> dict[str, Any]:
    hints = logic_hints_for_findings(findings)
    return {
        "schema": "logic-hints/1.0",
        "hint_count": len(hints),
        "pilot_patterns": pilot_pattern_count(findings),
        "compose_pack": _COMPOSE_PACK,
        "hints": hints,
    }
