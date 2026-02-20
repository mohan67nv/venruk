"""
V1-2 — Atomic Report Writes.

Context
-------
All four report writers (json_report, sarif, markdown, html) call
``output_path.write_text(content, encoding="utf-8")`` directly.  A process
kill or disk-full event during that write can leave a partially-written report
file.  CI/CD pipelines that ingest these reports (GitHub Advanced Security for
SARIF, audit dashboards for JSON, etc.) may fail to parse truncated files.

Fix (identical pattern for every writer):
    1. Serialize to string  (already done today)
    2. Open ``<report>.<ext>.tmp`` in the same directory as the target
    3. Write the payload
    4. flush()
    5. fsync()
    6. close()          (context-manager)
    7. os.replace(tmp, target)

Phase 1 — RED
-------------
  RW-R1  json_report writes directly via write_text (no os.replace today)
  RW-R2  sarif      writes directly via write_text
  RW-R3  markdown   writes directly via write_text
  RW-R4  html       writes directly via write_text

Phase 2 — GREEN
---------------
Group RW-J  (json_report atomicity)
  RW-J1   os.replace() called for final rename
  RW-J2   temp file used as source of os.replace()
  RW-J3   no .tmp after successful write
  RW-J4   original intact when tmp write fails

Group RW-S  (sarif atomicity)
  RW-S1   os.replace() called for final rename
  RW-S2   temp file used as source of os.replace()
  RW-S3   no .tmp after successful write
  RW-S4   original intact when tmp write fails

Group RW-M  (markdown atomicity)
  RW-M1   os.replace() called for final rename
  RW-M2   temp file used as source of os.replace()
  RW-M3   no .tmp after successful write
  RW-M4   original intact when tmp write fails

Group RW-H  (html atomicity)
  RW-H1   os.replace() called for final rename
  RW-H2   temp file used as source of os.replace()
  RW-H3   no .tmp after successful write
  RW-H4   original intact when tmp write fails

Group RW-C  (content correctness across all writers)
  RW-C1   JSON round-trip: contents identical after atomic write
  RW-C2   SARIF round-trip: contents identical after atomic write
  RW-C3   Markdown round-trip: contents identical after atomic write
  RW-C4   HTML round-trip: contents identical after atomic write
  RW-C5   Unicode preserved in all four formats
  RW-C6   String-only path (output_path=None) returns string, no file written

Group RW-B  (backward compatibility)
  RW-B1   Output file names unchanged (no .tmp extension in final name)
  RW-B2   generate_report() facade still works for all four formats
  RW-B3   output_path.parent created if missing (existing mkdir behavior)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanResult,
    ScanMode,
    Severity,
)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _finding(fid: str = "f1", fp: str = "src/app.py") -> Finding:
    return Finding(
        id=fid,
        title="SQL Injection",
        description="Unsanitized input reaches db.execute()",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=fp, start_line=42, end_line=42, snippet="db.execute(q)"),
        rule_id="SQLI-001",
        scanner="sast",
    )


def _scan_result(findings=None) -> ScanResult:
    from venruk.core.models import ScoreCard, Grade
    return ScanResult(
        scan_id="test-scan-v1-2",
        project_name="test-project",
        scan_mode=ScanMode.FULL,
        findings=findings or [_finding()],
        files_scanned=1,
        scores=ScoreCard(
            overall_score=72.0,
            security_score=60.0,
            quality_score=80.0,
            grade=Grade.B,
        ),
    )


def _assert_uses_os_replace(report_fn, *args, **kwargs):
    """Call report_fn and assert os.replace() is invoked exactly once."""
    replace_calls = []
    original_replace = os.replace

    def patched_replace(src, dst):
        replace_calls.append((str(src), str(dst)))
        return original_replace(src, dst)

    with patch("os.replace", side_effect=patched_replace):
        report_fn(*args, **kwargs)

    assert len(replace_calls) == 1, (
        f"Expected os.replace() called once, got {len(replace_calls)}"
    )
    return replace_calls[0]


def _assert_no_direct_write_text(report_fn, output_path, *args, **kwargs):
    """Assert report_fn does NOT call write_text directly on the final output_path."""
    write_calls = []
    original_write_text = Path.write_text

    def patched_write_text(self_path, data, encoding=None, errors=None):
        write_calls.append(str(self_path))
        return original_write_text(self_path, data, encoding=encoding)

    with patch.object(Path, "write_text", patched_write_text):
        report_fn(*args, **kwargs)

    direct = [p for p in write_calls if p == str(output_path)]
    assert direct == [], (
        f"Report writer must NOT call write_text() directly on {output_path}. Got: {direct}"
    )


# ---------------------------------------------------------------------------
# Phase 1 — RED: prove direct write_text today
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """Prove that all four writers call write_text() directly (no os.replace)."""

    def test_RW_R1_json_report_uses_write_text_directly(self, tmp_path):
        """RED: json_report writes directly via write_text (no os.replace)."""
        from venruk.reports.json_report import generate_json_report

        out = tmp_path / "report.json"
        result = _scan_result()

        replace_calls = []
        original_replace = os.replace

        def patched_replace(src, dst):
            replace_calls.append((src, dst))
            return original_replace(src, dst)

        with patch("os.replace", side_effect=patched_replace):
            generate_json_report(result, out)

        assert len(replace_calls) == 1, (
            "F-ATOMIC-REPORT: json_report must call os.replace() — not write_text directly"
        )

    def test_RW_R2_sarif_uses_write_text_directly(self, tmp_path):
        """RED: sarif writes directly via write_text (no os.replace)."""
        from venruk.reports.sarif import generate_sarif_report

        out = tmp_path / "report.sarif"
        result = _scan_result()

        replace_calls = []
        original_replace = os.replace

        def patched_replace(src, dst):
            replace_calls.append((src, dst))
            return original_replace(src, dst)

        with patch("os.replace", side_effect=patched_replace):
            generate_sarif_report(result, out)

        assert len(replace_calls) == 1, (
            "F-ATOMIC-REPORT: sarif must call os.replace() — not write_text directly"
        )

    def test_RW_R3_markdown_uses_write_text_directly(self, tmp_path):
        """RED: markdown writes directly via write_text (no os.replace)."""
        from venruk.reports.markdown import generate_markdown_report

        out = tmp_path / "report.md"
        result = _scan_result()

        replace_calls = []
        original_replace = os.replace

        def patched_replace(src, dst):
            replace_calls.append((src, dst))
            return original_replace(src, dst)

        with patch("os.replace", side_effect=patched_replace):
            generate_markdown_report(result, out)

        assert len(replace_calls) == 1, (
            "F-ATOMIC-REPORT: markdown must call os.replace() — not write_text directly"
        )

    def test_RW_R4_html_uses_write_text_directly(self, tmp_path):
        """RED: html writes directly via write_text (no os.replace)."""
        from venruk.reports.html import generate_html_report

        out = tmp_path / "report.html"
        result = _scan_result()

        replace_calls = []
        original_replace = os.replace

        def patched_replace(src, dst):
            replace_calls.append((src, dst))
            return original_replace(src, dst)

        with patch("os.replace", side_effect=patched_replace):
            generate_html_report(result, out)

        assert len(replace_calls) == 1, (
            "F-ATOMIC-REPORT: html must call os.replace() — not write_text directly"
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: JSON report atomicity
# ---------------------------------------------------------------------------

class TestJsonReportAtomicity:
    """Group RW-J."""

    def test_RW_J1_os_replace_called(self, tmp_path):
        from venruk.reports.json_report import generate_json_report
        out = tmp_path / "report.json"
        src, dst = _assert_uses_os_replace(generate_json_report, _scan_result(), out)
        assert dst == str(out)

    def test_RW_J2_temp_file_is_source(self, tmp_path):
        from venruk.reports.json_report import generate_json_report
        out = tmp_path / "report.json"
        src, dst = _assert_uses_os_replace(generate_json_report, _scan_result(), out)
        assert ".tmp" in src
        assert str(tmp_path) in src

    def test_RW_J3_no_tmp_after_write(self, tmp_path):
        from venruk.reports.json_report import generate_json_report
        out = tmp_path / "report.json"
        generate_json_report(_scan_result(), out)
        assert list(tmp_path.glob("*.tmp")) == []

    def test_RW_J4_original_intact_on_tmp_failure(self, tmp_path):
        from venruk.reports.json_report import generate_json_report
        out = tmp_path / "report.json"
        # First write: valid report
        generate_json_report(_scan_result(), out)
        original = out.read_text()

        # Second write: simulate disk-full on tmp write
        def fail_on_tmp(path, mode="r", **kwargs):
            if str(path).endswith(".tmp"):
                raise IOError("Simulated disk full")
            return open.__wrapped__(path, mode, **kwargs) if hasattr(open, "__wrapped__") else _real_open(path, mode, **kwargs)

        _real_open = open
        with patch("builtins.open", side_effect=fail_on_tmp):
            try:
                generate_json_report(_scan_result([_finding("should-not-appear")]), out)
            except Exception:
                pass

        assert out.read_text() == original


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: SARIF report atomicity
# ---------------------------------------------------------------------------

class TestSarifReportAtomicity:
    """Group RW-S."""

    def test_RW_S1_os_replace_called(self, tmp_path):
        from venruk.reports.sarif import generate_sarif_report
        out = tmp_path / "report.sarif"
        src, dst = _assert_uses_os_replace(generate_sarif_report, _scan_result(), out)
        assert dst == str(out)

    def test_RW_S2_temp_file_is_source(self, tmp_path):
        from venruk.reports.sarif import generate_sarif_report
        out = tmp_path / "report.sarif"
        src, dst = _assert_uses_os_replace(generate_sarif_report, _scan_result(), out)
        assert ".tmp" in src
        assert str(tmp_path) in src

    def test_RW_S3_no_tmp_after_write(self, tmp_path):
        from venruk.reports.sarif import generate_sarif_report
        out = tmp_path / "report.sarif"
        generate_sarif_report(_scan_result(), out)
        assert list(tmp_path.glob("*.tmp")) == []

    def test_RW_S4_original_intact_on_tmp_failure(self, tmp_path):
        from venruk.reports.sarif import generate_sarif_report
        out = tmp_path / "report.sarif"
        generate_sarif_report(_scan_result(), out)
        original = out.read_text()

        _real_open = open

        def fail_on_tmp(path, mode="r", **kwargs):
            if str(path).endswith(".tmp"):
                raise IOError("Simulated disk full")
            return _real_open(path, mode, **kwargs)

        with patch("builtins.open", side_effect=fail_on_tmp):
            try:
                generate_sarif_report(_scan_result([_finding("new")]), out)
            except Exception:
                pass

        assert out.read_text() == original


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: Markdown report atomicity
# ---------------------------------------------------------------------------

class TestMarkdownReportAtomicity:
    """Group RW-M."""

    def test_RW_M1_os_replace_called(self, tmp_path):
        from venruk.reports.markdown import generate_markdown_report
        out = tmp_path / "report.md"
        src, dst = _assert_uses_os_replace(generate_markdown_report, _scan_result(), out)
        assert dst == str(out)

    def test_RW_M2_temp_file_is_source(self, tmp_path):
        from venruk.reports.markdown import generate_markdown_report
        out = tmp_path / "report.md"
        src, dst = _assert_uses_os_replace(generate_markdown_report, _scan_result(), out)
        assert ".tmp" in src
        assert str(tmp_path) in src

    def test_RW_M3_no_tmp_after_write(self, tmp_path):
        from venruk.reports.markdown import generate_markdown_report
        out = tmp_path / "report.md"
        generate_markdown_report(_scan_result(), out)
        assert list(tmp_path.glob("*.tmp")) == []

    def test_RW_M4_original_intact_on_tmp_failure(self, tmp_path):
        from venruk.reports.markdown import generate_markdown_report
        out = tmp_path / "report.md"
        generate_markdown_report(_scan_result(), out)
        original = out.read_text()

        _real_open = open

        def fail_on_tmp(path, mode="r", **kwargs):
            if str(path).endswith(".tmp"):
                raise IOError("Simulated disk full")
            return _real_open(path, mode, **kwargs)

        with patch("builtins.open", side_effect=fail_on_tmp):
            try:
                generate_markdown_report(_scan_result([_finding("new")]), out)
            except Exception:
                pass

        assert out.read_text() == original


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: HTML report atomicity
# ---------------------------------------------------------------------------

class TestHtmlReportAtomicity:
    """Group RW-H."""

    def test_RW_H1_os_replace_called(self, tmp_path):
        from venruk.reports.html import generate_html_report
        out = tmp_path / "report.html"
        src, dst = _assert_uses_os_replace(generate_html_report, _scan_result(), out)
        assert dst == str(out)

    def test_RW_H2_temp_file_is_source(self, tmp_path):
        from venruk.reports.html import generate_html_report
        out = tmp_path / "report.html"
        src, dst = _assert_uses_os_replace(generate_html_report, _scan_result(), out)
        assert ".tmp" in src
        assert str(tmp_path) in src

    def test_RW_H3_no_tmp_after_write(self, tmp_path):
        from venruk.reports.html import generate_html_report
        out = tmp_path / "report.html"
        generate_html_report(_scan_result(), out)
        assert list(tmp_path.glob("*.tmp")) == []

    def test_RW_H4_original_intact_on_tmp_failure(self, tmp_path):
        from venruk.reports.html import generate_html_report
        out = tmp_path / "report.html"
        generate_html_report(_scan_result(), out)
        original = out.read_text()

        _real_open = open

        def fail_on_tmp(path, mode="r", **kwargs):
            if str(path).endswith(".tmp"):
                raise IOError("Simulated disk full")
            return _real_open(path, mode, **kwargs)

        with patch("builtins.open", side_effect=fail_on_tmp):
            try:
                generate_html_report(_scan_result([_finding("new")]), out)
            except Exception:
                pass

        assert out.read_text() == original


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: content correctness
# ---------------------------------------------------------------------------

class TestContentCorrectness:
    """Group RW-C: data integrity through atomic write."""

    def test_RW_C1_json_round_trip(self, tmp_path):
        from venruk.reports.json_report import generate_json_report
        result = _scan_result()
        out = tmp_path / "report.json"
        expected_str = generate_json_report(result)      # string-only call
        generate_json_report(result, out)
        assert json.loads(out.read_text()) == json.loads(expected_str)

    def test_RW_C2_sarif_round_trip(self, tmp_path):
        from venruk.reports.sarif import generate_sarif_report
        result = _scan_result()
        out = tmp_path / "report.sarif"
        expected_str = generate_sarif_report(result)
        generate_sarif_report(result, out)
        assert json.loads(out.read_text()) == json.loads(expected_str)

    def test_RW_C3_markdown_round_trip(self, tmp_path):
        from venruk.reports.markdown import generate_markdown_report
        result = _scan_result()
        out = tmp_path / "report.md"
        expected_str = generate_markdown_report(result)
        generate_markdown_report(result, out)
        assert out.read_text(encoding="utf-8") == expected_str

    def test_RW_C4_html_round_trip(self, tmp_path):
        from venruk.reports.html import generate_html_report
        result = _scan_result()
        out = tmp_path / "report.html"
        expected_str = generate_html_report(result)
        generate_html_report(result, out)
        assert out.read_text(encoding="utf-8") == expected_str

    def test_RW_C5_unicode_preserved_all_formats(self, tmp_path):
        """Unicode in finding title survives atomic write for all four writers."""
        from venruk.reports.json_report import generate_json_report
        from venruk.reports.sarif import generate_sarif_report
        from venruk.reports.markdown import generate_markdown_report
        from venruk.reports.html import generate_html_report

        f = Finding(
            id="uni-1",
            title="SQL Injection — 日本語テスト 🔒",
            description="Unicode desc: 🎯",
            severity=Severity.HIGH,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/app.py", start_line=1, end_line=1, snippet=""),
            rule_id="SQLI-001",
            scanner="sast",
        )
        result = _scan_result(findings=[f])
        marker = "日本語テスト"

        # Plain-text formats: marker must appear literally in file bytes.
        for fmt, fn, ext in [
            ("md", generate_markdown_report, ".md"),
            ("html", generate_html_report, ".html"),
        ]:
            out = tmp_path / f"unicode_report{ext}"
            fn(result, out)
            content = out.read_text(encoding="utf-8")
            assert marker in content, f"Unicode not preserved in {fmt} report"

        # JSON-based formats (json, sarif) use \uXXXX escapes; verify via round-trip.
        json_out = tmp_path / "unicode_report.json"
        generate_json_report(result, json_out)
        parsed_json = json.loads(json_out.read_text(encoding="utf-8"))
        titles_json = [f["title"] for f in parsed_json.get("findings", [])]
        assert any(marker in t for t in titles_json), "Unicode not preserved in json report round-trip"

        sarif_out = tmp_path / "unicode_report.sarif"
        generate_sarif_report(result, sarif_out)
        parsed_sarif = json.loads(sarif_out.read_text(encoding="utf-8"))
        sarif_text = json.dumps(parsed_sarif, ensure_ascii=False)
        assert marker in sarif_text, "Unicode not preserved in sarif report round-trip"

    def test_RW_C6_string_only_no_file_written(self, tmp_path):
        """output_path=None: returns string, writes no file."""
        from venruk.reports.json_report import generate_json_report
        from venruk.reports.sarif import generate_sarif_report
        from venruk.reports.markdown import generate_markdown_report
        from venruk.reports.html import generate_html_report

        result = _scan_result()
        for fn in [generate_json_report, generate_sarif_report,
                   generate_markdown_report, generate_html_report]:
            s = fn(result, None)
            assert isinstance(s, str) and len(s) > 0
        assert list(tmp_path.iterdir()) == []


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: backward compatibility
# ---------------------------------------------------------------------------

class TestBackwardCompatibility:
    """Group RW-B."""

    def test_RW_B1_output_filename_unchanged(self, tmp_path):
        """Final files keep their original extension, no .tmp suffix."""
        from venruk.reports.json_report import generate_json_report
        from venruk.reports.sarif import generate_sarif_report
        from venruk.reports.markdown import generate_markdown_report
        from venruk.reports.html import generate_html_report

        result = _scan_result()
        for fn, name in [
            (generate_json_report, "r.json"),
            (generate_sarif_report, "r.sarif"),
            (generate_markdown_report, "r.md"),
            (generate_html_report, "r.html"),
        ]:
            out = tmp_path / name
            fn(result, out)
            assert out.exists(), f"{name} must exist after write"
            assert not (tmp_path / (name + ".tmp")).exists(), f"{name}.tmp must not remain"

    def test_RW_B2_generate_report_facade(self, tmp_path):
        """generate_report() facade still dispatches correctly for all formats."""
        from venruk.reports.generator import generate_report

        result = _scan_result()
        for fmt, ext in [("json", ".json"), ("sarif", ".sarif"),
                         ("markdown", ".md"), ("html", ".html")]:
            out = tmp_path / f"facade_report{ext}"
            content = generate_report(result, fmt, out)
            assert out.exists()
            assert isinstance(content, str) and len(content) > 0

    def test_RW_B3_parent_dir_created_if_missing(self, tmp_path):
        """output_path.parent is created when it does not exist (existing behavior)."""
        from venruk.reports.json_report import generate_json_report
        out = tmp_path / "sub" / "deep" / "report.json"
        generate_json_report(_scan_result(), out)
        assert out.exists()
