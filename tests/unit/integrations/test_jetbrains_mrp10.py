"""MRP-10 / ES9 — JetBrains findings client."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.integrations.jetbrains import JetBrainsFindingsClient


def test_jetbrains_client_returns_empty_without_scan(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    client = JetBrainsFindingsClient(root)
    assert client.load_findings() == []
    summary = client.summary()
    assert summary["finding_count"] == 0


def test_jetbrains_client_maps_findings(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    finding = MagicMock()
    finding.id = "SEC-001"
    finding.title = "Hardcoded secret"
    finding.severity = MagicMock(value="high")
    finding.rule_id = "secrets.detect"
    finding.location = MagicMock(file_path="app.py", line=10)
    scan = MagicMock(findings=[finding])
    context = MagicMock(scan_result=scan)

    with (
        patch("venruk.integrations.jetbrains.client.StoreFactory.resolve") as store_factory,
        patch("venruk.integrations.jetbrains.client.IntelligenceContextProvider") as provider_cls,
    ):
        store_factory.return_value = MagicMock()
        provider_cls.return_value.load_latest.return_value = MagicMock(ok=True, context=context)
        summary = JetBrainsFindingsClient(root).summary()

    assert summary["finding_count"] == 1
    assert summary["findings"][0]["finding_id"] == "SEC-001"
