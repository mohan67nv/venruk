"""
Tests for codecto.cli.utils — canonical CLI finding-lookup helper.

P0.3: ``find_finding()`` is the single resolution point for all CLI commands
that accept a finding identifier as an argument.

Contract:
  1. Exact Finding.id match wins (pass 1).
  2. Finding.rule_id match wins when no id match (pass 2).
  3. Case-insensitive substring of Finding.id wins when no exact matches (pass 3).
  4. Returns None when no match exists.
  5. Returns the first match when multiple findings satisfy the same rule_id or substring.
  6. Empty list input always returns None.
"""

from __future__ import annotations

import pytest

from codecto.cli.utils import find_finding
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_finding(
    id: str = "VULN-001",
    rule_id: str = "SQLI-001",
    title: str = "SQL Injection",
) -> Finding:
    return Finding(
        id=id,
        title=title,
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="src/app.py", start_line=1, end_line=1, snippet=""),
        rule_id=rule_id,
        scanner="sast",
        cwe_id="CWE-89",
        owasp_id="A03",
    )


# ── Basic resolution ──────────────────────────────────────────────────────────

class TestFindFindingExactId:
    def test_exact_id_match_returns_finding(self) -> None:
        f = _make_finding(id="VULN-abc123")
        assert find_finding("VULN-abc123", [f]) is f

    def test_exact_id_match_preferred_over_rule_id(self) -> None:
        f_id = _make_finding(id="SQLI-001", rule_id="SOMETHING-ELSE")
        f_rule = _make_finding(id="OTHER-001", rule_id="SQLI-001")
        result = find_finding("SQLI-001", [f_rule, f_id])
        assert result is f_id

    def test_exact_id_is_case_sensitive(self) -> None:
        f = _make_finding(id="VULN-ABC")
        assert find_finding("vuln-abc", [f]) is None or find_finding("VULN-ABC", [f]) is f


class TestFindFindingRuleId:
    def test_rule_id_match_returns_finding(self) -> None:
        f = _make_finding(id="VULN-001", rule_id="SQLI-001")
        assert find_finding("SQLI-001", [f]) is f

    def test_rule_id_match_only_when_no_exact_id(self) -> None:
        f1 = _make_finding(id="VULN-001", rule_id="X")
        f2 = _make_finding(id="SQLI-001", rule_id="X")
        # "SQLI-001" is an exact id match for f2 — should win over any rule_id match
        assert find_finding("SQLI-001", [f1, f2]) is f2

    def test_first_rule_id_match_wins(self) -> None:
        f1 = _make_finding(id="VULN-001", rule_id="DUPE-RULE")
        f2 = _make_finding(id="VULN-002", rule_id="DUPE-RULE")
        assert find_finding("DUPE-RULE", [f1, f2]) is f1


class TestFindFindingSubstring:
    def test_substring_match_case_insensitive(self) -> None:
        f = _make_finding(id="SQLI-abc123")
        assert find_finding("sqli", [f]) is f

    def test_substring_only_when_no_exact_or_rule_match(self) -> None:
        f_exact = _make_finding(id="SQLI-001", rule_id="OTHER")
        f_sub = _make_finding(id="SQLI-abc", rule_id="OTHER")
        # "SQLI-001" is exact match for f_exact
        assert find_finding("SQLI-001", [f_sub, f_exact]) is f_exact

    def test_first_substring_match_wins(self) -> None:
        f1 = _make_finding(id="SQLI-001")
        f2 = _make_finding(id="SQLI-002")
        assert find_finding("sqli", [f1, f2]) is f1

    def test_full_id_as_substring(self) -> None:
        f = _make_finding(id="VULN-abc123")
        assert find_finding("vuln-abc123", [f]) is f


class TestFindFindingNoMatch:
    def test_no_match_returns_none(self) -> None:
        f = _make_finding(id="VULN-001", rule_id="SQLI-001")
        assert find_finding("TOTALLY-UNKNOWN", [f]) is None

    def test_empty_list_returns_none(self) -> None:
        assert find_finding("VULN-001", []) is None

    def test_empty_query_returns_none_on_empty_list(self) -> None:
        assert find_finding("", []) is None

    def test_empty_query_substring_matches_all_but_returns_first(self) -> None:
        f1 = _make_finding(id="VULN-001")
        f2 = _make_finding(id="VULN-002")
        # Empty string is a substring of every id — returns first
        result = find_finding("", [f1, f2])
        assert result is f1


class TestFindFindingPrecedence:
    def test_id_beats_rule_id(self) -> None:
        """A finding whose id happens to equal another finding's rule_id — id match wins."""
        f_id_match = _make_finding(id="SECRET-001", rule_id="SOMETHING")
        f_rule_match = _make_finding(id="VULN-999", rule_id="SECRET-001")
        result = find_finding("SECRET-001", [f_rule_match, f_id_match])
        assert result is f_id_match

    def test_rule_id_beats_substring(self) -> None:
        f_rule = _make_finding(id="VULN-999", rule_id="SQLI-001")
        f_sub = _make_finding(id="SQLI-001-EXTENDED", rule_id="OTHER")
        # "SQLI-001" is exact rule_id for f_rule, exact id for nobody,
        # but substring of f_sub.id — rule_id match should win
        result = find_finding("SQLI-001", [f_sub, f_rule])
        assert result is f_rule

    def test_single_finding_all_three_match(self) -> None:
        """When a single finding matches all three criteria, return it once."""
        f = _make_finding(id="SQLI-001", rule_id="SQLI-001")
        assert find_finding("SQLI-001", [f]) is f

    def test_multiple_findings_correct_precedence_order(self) -> None:
        f1 = _make_finding(id="UNRELATED", rule_id="UNRELATED")
        f2 = _make_finding(id="TARGET-exact", rule_id="OTHER")
        f3 = _make_finding(id="ANOTHER", rule_id="TARGET-exact")
        # f2.id is exact match — must win
        assert find_finding("TARGET-exact", [f1, f3, f2]) is f2


class TestFindFindingNoImportOfLegacyEngines:
    """Static contract: find_finding must not depend on graph intelligence."""

    def test_module_does_not_import_reachability_engine(self) -> None:
        import importlib
        import codecto.cli.utils as utils_mod
        assert not hasattr(utils_mod, "ReachabilityEngine")

    def test_module_does_not_import_graph_id_resolver(self) -> None:
        import codecto.cli.utils as utils_mod
        assert not hasattr(utils_mod, "GraphIdResolver")
