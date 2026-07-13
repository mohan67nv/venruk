"""NE-1 — reject-first blueprint audit."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_blueprint_audit import (
    audit_native_engine_blueprint,
    write_ne1_evidence,
)


def test_ne1_blueprint_audit_zero_omissions() -> None:
    from venruk.platform.native_engine_blueprint_audit import write_ne1_evidence

    write_ne1_evidence(repo_root=Path("."))
    audit = audit_native_engine_blueprint(repo_root=Path("."))
    ne1_checks = [c for c in audit["checks"] if c["sprint"] == "NE-1"]
    assert all(c["present"] for c in ne1_checks)


def test_ne1_benchmark_evidence_written() -> None:
    path = write_ne1_evidence(repo_root=Path("."))
    assert path.is_file()
    assert path.name == "ne-1-benchmark.json"
