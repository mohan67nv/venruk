"""Java/Go beta scanner tests (MRP-03 / ES3)."""

from __future__ import annotations

from pathlib import Path

from venruk.scanners.sast.rules.injection_go import check_go_source
from venruk.scanners.sast.rules.injection_java import check_java_source

JAVA_SAMPLE = Path(__file__).parent / "java" / "VulnerableController.java"
GO_SAMPLE = Path(__file__).parent / "go" / "vulnerable_handler.go"


def test_java_beta_detects_sql_and_secret() -> None:
    source = JAVA_SAMPLE.read_text(encoding="utf-8")
    rules = {f.rule_id for f in check_java_source(source, str(JAVA_SAMPLE), "test")}
    assert "CC-JVA-001" in rules
    assert "CC-JVA-002" in rules


def test_go_beta_detects_sql_and_exec() -> None:
    source = GO_SAMPLE.read_text(encoding="utf-8")
    rules = {f.rule_id for f in check_go_source(source, str(GO_SAMPLE), "test")}
    assert "CC-GO-001" in rules
    assert "CC-GO-002" in rules
