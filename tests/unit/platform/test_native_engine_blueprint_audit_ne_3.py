"""NE-3 — blueprint audit extensions."""

from __future__ import annotations

from pathlib import Path

from venruk.platform.native_engine_blueprint_audit import audit_native_engine_blueprint


def test_ne3_blueprint_audit_zero_omissions() -> None:
    report = audit_native_engine_blueprint(repo_root=Path("."))
    assert report["sprint"] in {"NE-3", "NE-4", "NE-5", "NE-6", "NE-7", "NE-8"}
    assert report["zero_omissions"] is True
    assert report["gates_pass"] is True
