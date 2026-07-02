"""NE-2 — reject-first blueprint audit."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_blueprint_audit import (
    audit_native_engine_blueprint,
    write_ne2_evidence,
)


def test_ne2_blueprint_audit_zero_omissions() -> None:
    write_ne2_evidence(repo_root=Path("."))
    audit = audit_native_engine_blueprint(repo_root=Path("."))
    assert audit["sprint"] in {"NE-2", "NE-3", "NE-4", "NE-5", "NE-6", "NE-7", "NE-8"}
    assert audit["zero_omissions"] is True
    assert audit["gates_pass"] is True
