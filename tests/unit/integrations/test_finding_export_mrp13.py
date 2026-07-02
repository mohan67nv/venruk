"""MRP-13 / ES12 — finding export to Jira/Linear."""
from __future__ import annotations

from venruk.integrations.finding_export import export_finding_to_jira, export_finding_to_linear


def test_export_finding_to_jira_dry_run() -> None:
    result = export_finding_to_jira(
        title="SQL injection in auth handler",
        description="Parameterize query in app/auth.py",
        severity="high",
    )
    assert result.provider == "jira"
    assert result.dry_run is True
    assert result.external_id.startswith("DRY-")


def test_export_finding_to_linear_stub() -> None:
    result = export_finding_to_linear(
        title="Rotate exposed API key",
        description="Secret in config/prod.yml",
    )
    assert result.provider == "linear"
    assert result.dry_run is True
