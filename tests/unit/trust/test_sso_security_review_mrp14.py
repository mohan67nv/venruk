"""MRP-14 / P7-S2 — SSO security review sign-off."""
from __future__ import annotations

from pathlib import Path

from venruk.trust.sso_security_checklist import sso_security_report, verify_sso_security_controls


def test_sso_security_checklist_all_pass() -> None:
    results = verify_sso_security_controls(repo_root=Path("."))
    assert len(results) >= 8
    assert all(r.passed for r in results), [r for r in results if not r.passed]


def test_sso_security_report_schema() -> None:
    report = sso_security_report(repo_root=Path("."))
    assert report["schema"] == "sso-security-review/1.0"
    assert report["all_pass"] is True
