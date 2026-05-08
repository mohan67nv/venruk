"""Java/Go beta corpus (MRP-04 / ES3)."""

from __future__ import annotations

from pathlib import Path

from venruk.scanners.sast.rules.injection_go import check_go_source
from venruk.scanners.sast.rules.injection_java import check_java_source

CORPUS = Path(__file__).parent / "vulnerable_samples"


def test_java_sql_injection_sample() -> None:
    source = (CORPUS / "sql_injection_java.java").read_text(encoding="utf-8")
    found = {f.rule_id for f in check_java_source(source, "sql_injection_java.java", "sast")}
    assert "CC-JVA-001" in found


def test_go_sql_injection_sample() -> None:
    source = (CORPUS / "sql_injection_go.go").read_text(encoding="utf-8")
    found = {f.rule_id for f in check_go_source(source, "sql_injection_go.go", "sast")}
    assert "CC-GO-001" in found
