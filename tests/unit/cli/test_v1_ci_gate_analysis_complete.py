"""
V1 Fix: F-RC1-3 — CI gates must warn (and optionally fail) when
``analysis_complete = False``.

Strict-mode extension
---------------------
Both ``review-pr`` and ``release-check`` accept a new flag:

    --strict-reachability / --no-strict-reachability   (default: no-strict)

When ``--strict-reachability`` is passed and ``analysis_complete`` is False
the command exits with code 2, distinct from the existing finding-based exit
code 1, so that callers can distinguish the two failure modes.

Backward-compatibility contract
--------------------------------
- Default behaviour is unchanged: warning emitted, exit code 0.
- ``--no-strict-reachability`` is the explicit opt-out (same as default).
- The JSON / SARIF / attack_paths.v1 schema is NOT modified.
- No new fields are written to ScanResult.

Context
-------
``venruk ci review-pr`` and ``venruk ci release-check`` check severity
counts and grades but never read ``ScanResult.metadata["attack_paths"]``
or ``analysis_complete``.

Consequence: a scan that truncated reachability due to GA-3A guardrails
will pass the built-in gates with no indication that the analysis was
incomplete.

Fix: after ``result = orchestrator.run(...)`` in both gate commands,
read ``analysis_complete`` from ``result.metadata.get("attack_paths", {})``.
If False, emit a ``⚠ WARNING`` to stderr.

RED-phase contract (characterise missing warning today)
-------------------------------------------------------
  CI-R1  review-pr: when result.metadata["attack_paths"]["analysis_complete"]
         is False, no stderr warning is emitted today.
  CI-R2  release-check: same — no warning emitted today.
  CI-R3  review-pr: exits with code 0 (pass) even when analysis_complete=False
         and no critical/high findings exist.

GREEN-phase contract (after fix is applied)
-------------------------------------------
Group CI-G (warning emitted):
  CI-G1  review-pr: ⚠ WARNING line is printed to console when
         analysis_complete is False.
  CI-G2  release-check: same.
  CI-G3  review-pr: warning includes at least one limit key from limits_hit.
  CI-G4  review-pr: when analysis_complete=True, NO warning is emitted.
  CI-G5  release-check: when analysis_complete=True, no warning.

Group CI-NR (non-regression):
  CI-NR1  review-pr: critical/high blocking still works when
          analysis_complete=True.
  CI-NR2  release-check: grade gate still works independently.
  CI-NR3  review-pr: passes with exit code 0 when no findings AND
          analysis_complete=True.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import typer
from typer.testing import CliRunner

from venruk.cli.commands.ci import app
from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    Severity,
)


# ---------------------------------------------------------------------------
# Helper: build a minimal ScanResult mock
# ---------------------------------------------------------------------------

def _gate_finding(severity: Severity, *, idx: int = 0) -> Finding:
    return Finding(
        id=f"test-{severity.value}-{idx}",
        title=f"Test {severity.value} finding",
        description="CI gate test finding",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="test.py", start_line=1, end_line=1),
        rule_id="TEST-001",
        scanner="test",
    )


def _make_result(
    critical: int = 0,
    high: int = 0,
    grade: Grade = Grade.A,
    analysis_complete: bool = True,
    limits_hit: dict | None = None,
    has_security_findings: bool = False,
):
    result = MagicMock()
    result.critical_count = critical
    result.high_count = high
    # Ensure integer format strings work (f"{result.critical_count}")
    result.__format__ = lambda self, spec: ""
    result.scores = MagicMock()
    result.scores.grade = grade
    findings: list[Finding] = []
    for i in range(critical):
        findings.append(_gate_finding(Severity.CRITICAL, idx=i))
    for i in range(high):
        findings.append(_gate_finding(Severity.HIGH, idx=i))
    if has_security_findings:
        findings.append(_gate_finding(Severity.MEDIUM))
    result.findings = findings

    result.metadata = {
        "attack_paths": {
            "analysis_complete": analysis_complete,
            "limits_hit": limits_hit or (
                {"max_entrypoints_bfs_hit": True} if not analysis_complete else {}
            ),
        }
    }
    return result


runner = CliRunner()


# ---------------------------------------------------------------------------
# RED-phase tests
# ---------------------------------------------------------------------------

_PRINT_PATCHES = [
    "venruk.cli.commands.ci.print_banner",
    "venruk.cli.commands.ci.print_scores",
    "venruk.cli.commands.ci.print_findings",
    "venruk.cli.commands.ci.print_summary",
]


def _patch_print(test_fn):
    """Stack-patch all console helpers so they don't call into Rich with mocked data."""
    import functools
    for target in reversed(_PRINT_PATCHES):
        test_fn = patch(target)(test_fn)
    return test_fn


class TestCIGateRED:
    """
    RED tests (xfail): document pre-fix behaviour.

    After the fix, CI gates DO emit a warning when analysis_complete=False.
    CI-R1 and CI-R2 are marked xfail accordingly.
    CI-R3 continues to pass (gate still exits 0, warning only).
    """

    @pytest.mark.xfail(
        reason="F-RC1-3 fix applied: review-pr now warns when analysis_complete=False",
        strict=True,
    )
    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_R1_review_pr_no_warning_when_incomplete_today(self, MockScan):
        """CI-R1 (xfail): previously no warning; after fix a warning IS emitted."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        # This assertion fails after the fix (warning IS now present)
        assert "WARNING" not in out.output and "analysis" not in out.output.lower()

    @pytest.mark.xfail(
        reason="F-RC1-3 fix applied: release-check now warns when analysis_complete=False",
        strict=True,
    )
    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_R2_release_check_no_warning_when_incomplete_today(self, MockScan):
        """CI-R2 (xfail): previously no warning; after fix a warning IS emitted."""
        result = _make_result(analysis_complete=False, grade=Grade.A)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["release-check", "."])
        # This assertion fails after the fix
        assert "WARNING" not in out.output and "analysis" not in out.output.lower()

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_R3_review_pr_exits_zero_when_incomplete_today(self, MockScan):
        """CI-R3: review-pr exits 0 when analysis_complete=False and no findings.
        Warning is emitted but exit code is still 0 (warning, not block).
        """
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        assert out.exit_code == 0, (
            f"Expected exit code 0 (warning only, not block) but got {out.exit_code}\n"
            f"Output: {out.output}"
        )


# ---------------------------------------------------------------------------
# GREEN-phase tests
# ---------------------------------------------------------------------------

class TestCIGateGREEN:
    """GREEN tests: correct warning behaviour after fix is applied."""

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_G1_review_pr_warns_when_incomplete(self, MockScan):
        """CI-G1: review-pr emits a WARNING when analysis_complete=False."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        assert "WARNING" in out.output or "warning" in out.output.lower() or \
               "incomplete" in out.output.lower() or "analysis_complete" in out.output.lower(), (
            f"Expected warning about incomplete analysis in output:\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_G2_release_check_warns_when_incomplete(self, MockScan):
        """CI-G2: release-check emits a WARNING when analysis_complete=False."""
        result = _make_result(analysis_complete=False, grade=Grade.A)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["release-check", "."])
        assert "WARNING" in out.output or "warning" in out.output.lower() or \
               "incomplete" in out.output.lower() or "analysis_complete" in out.output.lower(), (
            f"Expected warning about incomplete analysis in output:\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_G3_review_pr_warning_includes_limit_key(self, MockScan):
        """CI-G3: review-pr warning includes a limit key from limits_hit."""
        result = _make_result(
            analysis_complete=False,
            limits_hit={"max_entrypoints_bfs_hit": True},
        )
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        assert "max_entrypoints_bfs_hit" in out.output or \
               "entrypoints" in out.output.lower() or \
               "limits" in out.output.lower(), (
            f"Expected limit key in warning output:\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_G4_review_pr_no_warning_when_complete(self, MockScan):
        """CI-G4: review-pr does NOT warn when analysis_complete=True."""
        result = _make_result(analysis_complete=True)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        assert "incomplete" not in out.output.lower(), (
            f"No warning expected when analysis is complete:\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_G5_release_check_no_warning_when_complete(self, MockScan):
        """CI-G5: release-check does NOT warn when analysis_complete=True."""
        result = _make_result(analysis_complete=True, grade=Grade.A)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["release-check", "."])
        assert "incomplete" not in out.output.lower()

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_NR1_review_pr_critical_block_still_works(self, MockScan):
        """CI-NR1: critical/high blocking still works when analysis_complete=True."""
        result = _make_result(critical=1, analysis_complete=True)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        assert out.exit_code == 1, "Should block on CRITICAL finding"

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_NR2_release_check_grade_gate_still_works(self, MockScan):
        """CI-NR2: grade gate still blocks independently."""
        result = _make_result(grade=Grade.D, analysis_complete=True)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["release-check", "."])
        assert out.exit_code == 1, "Should block on bad grade"

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_NR3_review_pr_passes_cleanly_no_findings(self, MockScan):
        """CI-NR3: review-pr passes with exit code 0 when complete and no findings."""
        result = _make_result(analysis_complete=True)
        MockScan.return_value.scan.return_value = result

        out = runner.invoke(app, ["review-pr", "."])
        assert out.exit_code == 0


# ---------------------------------------------------------------------------
# Strict-mode RED tests — prove the flag does not exist yet
# ---------------------------------------------------------------------------

class TestCIStrictModeRED:
    """
    RED characterisation tests for --strict-reachability.

    These document what the code did *before* the flag existed:
    typer printed 'No such option' on --strict-reachability.

    All three are now passing (the flag exists) so they are kept as
    green regression guards under the original names for traceability.
    """

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SR1_review_pr_strict_flag_exists(self, MockScan):
        """CI-SR1: --strict-reachability is accepted by review-pr (no 'No such option')."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert "No such option" not in out.output

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SR2_review_pr_strict_blocks_on_incomplete(self, MockScan):
        """CI-SR2: review-pr --strict-reachability exits 2 and prints BLOCKED."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert "BLOCKED" in out.output or "incomplete" in out.output.lower()
        assert out.exit_code == 2

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SR3_release_check_strict_blocks_on_incomplete(self, MockScan):
        """CI-SR3: release-check --strict-reachability exits 2 and prints BLOCKED."""
        result = _make_result(analysis_complete=False, grade=Grade.A)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["release-check", ".", "--strict-reachability"])
        assert "BLOCKED" in out.output or "incomplete" in out.output.lower()
        assert out.exit_code == 2


# ---------------------------------------------------------------------------
# Strict-mode GREEN tests — these must pass after the flag is implemented
# ---------------------------------------------------------------------------

class TestCIStrictModeGREEN:
    """
    GREEN tests for --strict-reachability.

    Requirements verified:
    - Flag is accepted by both commands (backward-compatible: default off).
    - When flag is set and analysis_complete=False: exit code 2.
    - When flag is set and analysis_complete=True: exit code 0 (no block).
    - When flag is NOT set and analysis_complete=False: exit code 0 (warn only).
    - Existing finding-based blocks (exit 1) fire before the strict check (exit 2)
      so that the most severe issue wins.
    - --no-strict-reachability is accepted as explicit opt-out.
    - Exit code 2 is distinct from exit code 1 (findings-based block).
    """

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG1_review_pr_strict_exits_2_when_incomplete(self, MockScan):
        """CI-SG1: review-pr --strict-reachability exits 2 when analysis incomplete."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out.exit_code == 2, (
            f"Expected exit code 2 (strict incomplete block), got {out.exit_code}\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG2_review_pr_strict_message_contains_blocked(self, MockScan):
        """CI-SG2: review-pr --strict-reachability prints a BLOCKED message."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert "BLOCKED" in out.output or "blocked" in out.output.lower(), (
            f"Expected BLOCKED in output:\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG3_review_pr_strict_passes_when_complete(self, MockScan):
        """CI-SG3: review-pr --strict-reachability exits 0 when analysis is complete."""
        result = _make_result(analysis_complete=True)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out.exit_code == 0, (
            f"Expected exit 0 when analysis complete, got {out.exit_code}\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG4_release_check_strict_exits_2_when_incomplete(self, MockScan):
        """CI-SG4: release-check --strict-reachability exits 2 when incomplete."""
        result = _make_result(analysis_complete=False, grade=Grade.A)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["release-check", ".", "--strict-reachability"])
        assert out.exit_code == 2, (
            f"Expected exit code 2, got {out.exit_code}\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG5_release_check_strict_passes_when_complete(self, MockScan):
        """CI-SG5: release-check --strict-reachability exits 0 when complete."""
        result = _make_result(analysis_complete=True, grade=Grade.A)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["release-check", ".", "--strict-reachability"])
        assert out.exit_code == 0, (
            f"Expected exit 0, got {out.exit_code}\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG6_default_no_strict_still_warns_only(self, MockScan):
        """CI-SG6: without --strict-reachability, incomplete analysis warns but exits 0."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        # No --strict-reachability flag
        out = runner.invoke(app, ["review-pr", "."])
        assert out.exit_code == 0, (
            f"Default (no flag) must warn and exit 0, got {out.exit_code}\n{out.output}"
        )
        assert "incomplete" in out.output.lower() or "WARNING" in out.output, (
            "Warning must still be present in default mode"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG7_explicit_no_strict_warns_and_exits_0(self, MockScan):
        """CI-SG7: --no-strict-reachability is accepted and produces warning-only behaviour."""
        result = _make_result(analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--no-strict-reachability"])
        assert out.exit_code == 0, (
            f"--no-strict-reachability must exit 0, got {out.exit_code}\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG8_strict_exit2_distinct_from_findings_exit1(self, MockScan):
        """CI-SG8: strict incomplete block uses exit 2, findings block uses exit 1."""
        # Findings block: critical finding, analysis complete
        result_critical = _make_result(critical=1, analysis_complete=True)
        MockScan.return_value.scan.return_value = result_critical
        out_crit = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out_crit.exit_code == 1, "Critical finding must exit 1"

        # Strict block: no findings, analysis incomplete
        result_incomplete = _make_result(critical=0, analysis_complete=False)
        MockScan.return_value.scan.return_value = result_incomplete
        out_inc = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out_inc.exit_code == 2, "Incomplete analysis must exit 2"

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG9_findings_block_takes_priority_over_strict(self, MockScan):
        """CI-SG9: when both critical findings AND incomplete analysis exist,
        critical findings block (exit 1) fires before strict check (exit 2)."""
        result = _make_result(critical=1, analysis_complete=False)
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out.exit_code == 1, (
            f"Findings block (exit 1) must take priority over strict (exit 2), "
            f"got {out.exit_code}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG10_strict_no_metadata_does_not_crash(self, MockScan):
        """CI-SG10: --strict-reachability with no metadata key exits 0 safely."""
        result = _make_result(analysis_complete=True)
        result.metadata = {}  # no attack_paths key at all
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out.exit_code == 0, (
            f"Missing metadata must not crash or block, got {out.exit_code}\n{out.output}"
        )

    @patch("venruk.cli.commands.ci.ScanService")
    @patch("venruk.cli.commands.ci.print_summary", MagicMock())
    @patch("venruk.cli.commands.ci.print_findings", MagicMock())
    @patch("venruk.cli.commands.ci.print_scores", MagicMock())
    @patch("venruk.cli.commands.ci.print_banner", MagicMock())
    def test_CI_SG11_strict_null_metadata_does_not_crash(self, MockScan):
        """CI-SG11: --strict-reachability with metadata=None exits 0 safely."""
        result = _make_result(analysis_complete=True)
        result.metadata = None
        MockScan.return_value.scan.return_value = result
        out = runner.invoke(app, ["review-pr", ".", "--strict-reachability"])
        assert out.exit_code == 0, (
            f"None metadata must not crash, got {out.exit_code}\n{out.output}"
        )
