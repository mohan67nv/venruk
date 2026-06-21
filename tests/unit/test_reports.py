"""
Unit tests for Phase 3 — Report generators.

Tests cover:
- JSON report structure and content
- SARIF 2.1.0 compliance
- Markdown report structure
- HTML report generation
- Format inference from file extension
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    ScanResult,
    ScoreCard,
    Severity,
)
from codecto.reports.generator import generate_report, infer_format_from_path
from codecto.reports.html import generate_html_report
from codecto.reports.json_report import generate_json_report
from codecto.reports.markdown import generate_markdown_report
from codecto.reports.sarif import generate_sarif_report

# ── Test fixtures ──────────────────────────────────────────────────────────────

def _make_finding(severity: Severity = Severity.HIGH) -> Finding:
    return Finding(
        id="TEST-001",
        title="Test Finding",
        description="A test finding for report generation.",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(
            file_path="src/app.py",
            start_line=42,
            end_line=42,
            snippet="cursor.execute(f'SELECT * FROM users WHERE id = {uid}')",
        ),
        rule_id="SAST-SQLI-001",
        scanner="sast",
        cwe_id="CWE-89",
        owasp_id="A03:2021",
        fix_suggestion="Use parameterized queries.",
        references=["https://owasp.org/Top10/A03_2021-Injection/"],
    )


def _make_result(findings: list[Finding] | None = None) -> ScanResult:
    return ScanResult(
        scan_id="test1234",
        project_name="test-project",
        timestamp=datetime(2024, 1, 15, 12, 0, tzinfo=UTC),
        duration_seconds=3.14,
        findings=findings or [],
        scores=ScoreCard(
            security_score=72.0,
            quality_score=85.0,
            maintainability_score=90.0,
            architecture_score=95.0,
            compliance_score=88.0,
            overall_score=80.0,
            grade=Grade.B,
        ),
        scanners_run=["sast", "secrets", "quality"],
        files_scanned=42,
        lines_scanned=3500,
        languages_detected=["python"],
        frameworks_detected=["flask"],
    )


# ── JSON report tests ──────────────────────────────────────────────────────────

class TestJsonReport:
    def test_produces_valid_json(self):
        result = _make_result([_make_finding()])
        output = generate_json_report(result)
        data = json.loads(output)  # Should not raise
        assert isinstance(data, dict)

    def test_contains_required_fields(self):
        result = _make_result([_make_finding()])
        data = json.loads(generate_json_report(result))
        assert "scan_id" in data
        assert "project_name" in data
        assert "findings" in data
        assert "scores" in data
        assert "summary" in data

    def test_finding_serialized_correctly(self):
        finding = _make_finding(Severity.CRITICAL)
        result = _make_result([finding])
        data = json.loads(generate_json_report(result))
        f = data["findings"][0]
        assert f["severity"] == "critical"
        assert f["cwe_id"] == "CWE-89"
        assert f["owasp_id"] == "A03:2021"

    def test_writes_to_file(self, tmp_path):
        result = _make_result()
        out = tmp_path / "report.json"
        generate_json_report(result, out)
        assert out.exists()
        assert json.loads(out.read_text())["project_name"] == "test-project"

    def test_empty_findings(self):
        result = _make_result([])
        data = json.loads(generate_json_report(result))
        assert data["summary"]["total"] == 0
        assert data["findings"] == []


# ── SARIF report tests ─────────────────────────────────────────────────────────

class TestSarifReport:
    def test_produces_valid_json(self):
        result = _make_result([_make_finding()])
        output = generate_sarif_report(result)
        data = json.loads(output)
        assert isinstance(data, dict)

    def test_sarif_version(self):
        result = _make_result()
        data = json.loads(generate_sarif_report(result))
        assert data["version"] == "2.1.0"
        assert "$schema" in data

    def test_tool_name_is_codecto(self):
        result = _make_result([_make_finding()])
        data = json.loads(generate_sarif_report(result))
        driver = data["runs"][0]["tool"]["driver"]
        assert driver["name"] == "CodeCTO"

    def test_rules_populated(self):
        result = _make_result([_make_finding()])
        data = json.loads(generate_sarif_report(result))
        rules = data["runs"][0]["tool"]["driver"]["rules"]
        assert len(rules) >= 1
        assert rules[0]["id"] == "SAST-SQLI-001"

    def test_results_populated(self):
        result = _make_result([_make_finding()])
        data = json.loads(generate_sarif_report(result))
        results = data["runs"][0]["results"]
        assert len(results) == 1
        assert results[0]["ruleId"] == "SAST-SQLI-001"

    def test_critical_mapped_to_error(self):
        result = _make_result([_make_finding(Severity.CRITICAL)])
        data = json.loads(generate_sarif_report(result))
        assert data["runs"][0]["results"][0]["level"] == "error"

    def test_medium_mapped_to_warning(self):
        result = _make_result([_make_finding(Severity.MEDIUM)])
        data = json.loads(generate_sarif_report(result))
        assert data["runs"][0]["results"][0]["level"] == "warning"

    def test_writes_to_file(self, tmp_path):
        result = _make_result([_make_finding()])
        out = tmp_path / "report.sarif"
        generate_sarif_report(result, out)
        assert out.exists()


# ── Markdown report tests ──────────────────────────────────────────────────────

class TestMarkdownReport:
    def test_contains_project_name(self):
        result = _make_result()
        md = generate_markdown_report(result)
        assert "test-project" in md

    def test_contains_score_table(self):
        result = _make_result()
        md = generate_markdown_report(result)
        assert "Score Card" in md
        assert "80" in md  # overall score

    def test_finding_appears_in_report(self):
        result = _make_result([_make_finding(Severity.HIGH)])
        md = generate_markdown_report(result)
        assert "SAST-SQLI-001" in md
        assert "Test Finding" in md

    def test_cwe_linked(self):
        result = _make_result([_make_finding()])
        md = generate_markdown_report(result)
        assert "CWE-89" in md

    def test_fix_suggestion_shown(self):
        result = _make_result([_make_finding()])
        md = generate_markdown_report(result)
        assert "parameterized queries" in md

    def test_no_findings_shows_clean(self):
        result = _make_result([])
        md = generate_markdown_report(result)
        assert "No issues found" in md

    def test_writes_to_file(self, tmp_path):
        result = _make_result()
        out = tmp_path / "report.md"
        generate_markdown_report(result, out)
        assert out.exists()


# ── HTML report tests ──────────────────────────────────────────────────────────

class TestHtmlReport:
    def test_produces_valid_html(self):
        result = _make_result()
        html = generate_html_report(result)
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html

    def test_contains_project_name(self):
        result = _make_result()
        html = generate_html_report(result)
        assert "test-project" in html

    def test_contains_grade(self):
        result = _make_result()
        html = generate_html_report(result)
        assert "B" in html  # letter grade

    def test_finding_rendered(self):
        result = _make_result([_make_finding()])
        html = generate_html_report(result)
        assert "SAST-SQLI-001" in html

    def test_html_escaping(self):
        """XSS test — dangerous chars should be escaped in output."""
        finding = _make_finding()
        # Inject a script tag into the title
        object.__setattr__(finding, 'title', '<script>alert(1)</script>')
        result = _make_result([finding])
        html = generate_html_report(result)
        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    def test_writes_to_file(self, tmp_path):
        result = _make_result()
        out = tmp_path / "report.html"
        generate_html_report(result, out)
        assert out.exists()
        assert out.stat().st_size > 1000


# ── Generator facade tests ─────────────────────────────────────────────────────

class TestReportGeneratorFacade:
    def test_json_format(self):
        result = _make_result()
        output = generate_report(result, format="json")
        json.loads(output)  # Should be valid JSON

    def test_sarif_format(self):
        result = _make_result()
        output = generate_report(result, format="sarif")
        data = json.loads(output)
        assert data["version"] == "2.1.0"

    def test_markdown_format(self):
        result = _make_result()
        output = generate_report(result, format="markdown")
        assert "# " in output

    def test_md_alias(self):
        result = _make_result()
        output = generate_report(result, format="md")
        assert "# " in output

    def test_html_format(self):
        result = _make_result()
        output = generate_report(result, format="html")
        assert "<!DOCTYPE html>" in output

    def test_invalid_format_raises(self):
        result = _make_result()
        with pytest.raises(ValueError, match="Unsupported"):
            generate_report(result, format="pdf")

    def test_infer_format_from_json(self):
        assert infer_format_from_path(Path("report.json")) == "json"

    def test_infer_format_from_sarif(self):
        assert infer_format_from_path(Path("report.sarif")) == "sarif"

    def test_infer_format_from_md(self):
        assert infer_format_from_path(Path("report.md")) == "markdown"

    def test_infer_format_from_html(self):
        assert infer_format_from_path(Path("report.html")) == "html"
